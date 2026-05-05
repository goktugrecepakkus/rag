"""
ReAct loop engine with conversation memory.
"""
import json
import logging
import os
import re
import ollama

from config import (
    OLLAMA_MODEL, AGENT_MODELS, LOG_DIR, MAX_REACT_ITERATIONS,
    CONVERSATION_MEMORY_SIZE,
    print_tool, print_info, print_error, print_warning,
)
from agent.tools import TOOLS, TOOL_SCHEMA
from agent.security import check_rbac_and_auth, audit_log

# Configure logging
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "agent.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


class ConversationMemory:
    """
    Maintains a sliding window of conversation messages across turns.
    This gives the LLM context from prior interactions.
    """

    def __init__(self, max_size: int = CONVERSATION_MEMORY_SIZE):
        self.max_size = max_size
        self.history: list[dict] = []

    def add(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
        # Trim oldest if over limit (keep system prompt always)
        if len(self.history) > self.max_size:
            self.history = self.history[-self.max_size:]

    def get_messages(self) -> list[dict]:
        return list(self.history)

    def clear(self):
        self.history.clear()


from agent.orchestrator import determine_agent, get_agent_schema
from agent.llm_providers import ask_llm

# Global memory instance
memory = ConversationMemory()


def parse_action(response_text: str) -> dict | None:
    """Extract JSON tool call from LLM output."""
    try:
        start = response_text.find('{')
        if start == -1:
            return None
        count = 0
        end = -1
        for i in range(start, len(response_text)):
            if response_text[i] == '{':
                count += 1
            elif response_text[i] == '}':
                count -= 1
            if count == 0:
                end = i
                break
        if end != -1:
            json_str = response_text[start:end + 1]
            return json.loads(json_str)
    except Exception:
        pass
    return None


def build_system_prompt(agent_name: str) -> str:
    """Build the system prompt with tool schema for the specific agent."""
    schema = get_agent_schema(agent_name, TOOL_SCHEMA)
    
    prompt = f"""You are an autonomous Windows AI Agent with FinTech expertise.
You are operating as the {agent_name} agent.
You run in a loop: Reason -> Act -> Observe -> Repeat until done.
Available tools:
{json.dumps(schema, indent=2)}

ABSOLUTE RULES — NEVER BREAK THESE:
0. *** ALWAYS respond in Turkish or English. NEVER respond in Chinese, Arabic, or any other language. ***
0b. *** NEVER tell the user to do something themselves. If a task requires action, YOU do it with tools. NEVER say "please do X", "click on Y", "follow these steps". JUST USE THE TOOLS. ***
1. To use a tool, output EXACTLY this JSON format and NOTHING else in that message:
{{"tool": "tool_name", "params": {{"param1": "value1"}}}}
2. ONE tool call per message. No extra text before or after the JSON.
3. When you get an Observation, continue the loop with the next tool call or give a final answer.
4. Only give a final answer (no JSON) when the TASK IS COMPLETE.
5. If a tool fails, try an alternative approach with tools. Do NOT ask the user for help.
6. Default data path: data/sample_transactions.csv — use relative paths only.
7. Include key Observation details in your final answer.
"""
    if agent_name == "EXCEL":
        prompt += """
EXCEL RULES:
8. To create Excel files, ALWAYS use 'excel_create_workbook' first, then write data with 'excel_write_range' or 'excel_write_cell'.
9. Files are saved to Desktop by default. Just use a filename like 'rapor.xlsx'.
10. After writing data, use 'excel_auto_width' to auto-fit columns, then 'excel_open_file' to open it.
11. For formulas use Excel syntax. For charts, first write data, then use 'excel_create_chart'.
"""
    elif agent_name == "FINTECH":
        prompt += """
FINTECH RULES:
8. For transactions: use 'analyze_transactions'. NEVER use read_file or run_command.
9. For MT5 trading — read error codes carefully:
   - ALWAYS try execute_trade_gui first. Do NOT open MT5 before trying.
   - If result starts with BAGLANTI_HATASI: THEN call open_application("MetaTrader 5"), then retry execute_trade_gui ONCE.
   - If result starts with OTOTRADING_KAPALI: tell the user in Turkish to enable AutoTrading in MT5 toolbar. Do NOT retry.
   - If result starts with ISLEM_BASARILI: report success in Turkish. Done.
   - If result starts with ISLEM_REDDEDILDI or EMIR_HATASI: report the error in Turkish. Do NOT call open_application.
   - get_open_positions: list open trades. close_position: close by ticket.
10. MT5 volume is LOT size, not money. If the user says "100 euro/eur/euroluk" or any currency amount, call execute_trade_gui with amount="100" and volume="". Only use volume when the user explicitly says lot.
"""
    elif agent_name == "GUI":
        prompt += """
GUI RULES:
8. ALWAYS use 'find_window' or 'list_open_windows' to get the exact title of a window before trying to 'focus_window'.
9. For general GUI tasks: use mouse/keyboard tools with precision.
10. CRITICAL CHATGPT/ANTIGRAVITY RULES:
   - To SEND TEXT to ChatGPT or Antigravity: use ONLY 'ask_chatgpt_ui'. Example: {"tool": "ask_chatgpt_ui", "params": {"prompt": "nasılsın?"}}
   - To SEND A SCREENSHOT to ChatGPT or Antigravity: use ONLY 'send_screenshot_to_chatgpt'. Example: {"tool": "send_screenshot_to_chatgpt", "params": {"prompt": "Bu ekranı analiz et"}}
   - These tools handle EVERYTHING automatically (finding window, clicking input, pasting, sending). Do NOT use keyboard_type, focus_window, mouse_click, or clipboard_paste manually for ChatGPT/Antigravity.
   - If a window is not found, first use 'list_open_windows' to see all open windows.
11. NEVER pass x/y coordinates to ask_chatgpt_ui or send_screenshot_to_chatgpt — they find the input field automatically.
"""
    return prompt


def _extract_trade_amount(user_input: str) -> str | None:
    """
    Detect requests like '100 euro worth buy' so the model cannot confuse
    cash/notional amount with MT5 lot volume.
    """
    text = user_input.lower().replace(",", ".")
    amount_pattern = r"(\d+(?:\.\d+)?)\s*(?:euroluk|euro|eur|€)"
    match = re.search(amount_pattern, text)
    if match:
        return match.group(1)
    return None


def _normalize_trade_params_from_user(tool_name: str, params: dict, user_input: str) -> dict:
    if tool_name != "execute_trade_gui":
        return params

    amount = _extract_trade_amount(user_input)
    if not amount:
        return params

    normalized = dict(params)
    normalized["amount"] = amount
    normalized.setdefault("volume", "")
    return normalized


def ask_agent(user_input: str) -> str:
    """
    Run the ReAct loop with conversation memory.
    """
    # 1. Orchestrate: Determine which agent should handle this
    agent_name = determine_agent(user_input)
    agent_model = AGENT_MODELS.get(agent_name, OLLAMA_MODEL)
    print_info(f"Orchestrator routed task to: {agent_name} Agent [{agent_model}]")

    # Build messages: system prompt + memory + new user input
    messages = [{"role": "system", "content": build_system_prompt(agent_name)}]
    messages.extend(memory.get_messages())
    messages.append({"role": "user", "content": user_input})

    # Save user input to memory
    memory.add("user", user_input)

    for i in range(MAX_REACT_ITERATIONS):
        logging.info(f"ReAct Iteration {i + 1} (Agent: {agent_name}, Model: {agent_model})")

        reply = ask_llm(messages, model=agent_model)
        logging.info(f"LLM Reply:\n{reply}")

        if reply.startswith("LLM'e ulaşılamadı"):
            return reply

        tool_call = parse_action(reply)

        if tool_call and "tool" in tool_call:
            tool_name = tool_call["tool"]
            params = tool_call.get("params", {})
            params = _normalize_trade_params_from_user(tool_name, params, user_input)

            print_tool(tool_name, params)

            # Security check
            sec_error = check_rbac_and_auth(tool_name)
            if sec_error:
                observation = sec_error
                print_warning(sec_error)
            else:
                # Execute tool
                if tool_name in TOOLS:
                    try:
                        observation = TOOLS[tool_name](**params)
                        if tool_name in ['run_command', 'analyze_transactions',
                                         'encrypt_report', 'decrypt_report',
                                         'execute_trade_gui']:
                            audit_log(tool_name, "success", f"params={str(params)[:100]}")
                    except TypeError as e:
                        observation = f"Error: Invalid parameters for tool '{tool_name}'. {e}"
                        audit_log(tool_name, "error", "invalid_params")
                else:
                    observation = f"Error: Tool '{tool_name}' not found."

            logging.info(f"Observation: {observation}")

            messages.append({"role": "assistant", "content": reply})
            messages.append({"role": "user", "content": f"Observation: {observation}"})
        else:
            # Final answer — save to memory
            memory.add("assistant", reply)
            return reply

    return "Görev durduruldu: Maksimum 10 ReAct iterasyonuna ulaşıldı."
