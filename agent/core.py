"""
ReAct loop engine with conversation memory.
"""
import json
import logging
import os
import ollama

from config import (
    OLLAMA_MODEL, LOG_DIR, MAX_REACT_ITERATIONS,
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


def build_system_prompt() -> str:
    """Build the system prompt with tool schema."""
    return f"""You are a helpful Windows assistant with FinTech expertise.
You run in a loop: Reason -> Act -> Observe.
Available tools (JSON schema):
{json.dumps(TOOL_SCHEMA, indent=2)}

CRITICAL RULES:
1. If you need to use a tool, output EXACTLY ONE tool call in JSON format. Do not list all tools.
2. Example of taking an action:
{{
  "tool": "get_system_info",
  "params": {{}}
}}
3. If you have finished the task or just want to chat, reply naturally WITHOUT any JSON brackets.
4. If a tool fails due to permissions or errors, explain it to the user.
5. The default sample data is located at the relative path: data/sample_transactions.csv
6. To analyze transactions, ALWAYS use the 'analyze_transactions' tool. Do NOT use 'read_file' or 'run_command' for transaction analysis. NEVER run 'python' on a .csv file.
7. Use relative paths exactly as provided. NEVER invent absolute paths like C:/Users/...

EXCEL RULES:
8. To create Excel files, ALWAYS use 'excel_create_workbook' first, then write data with 'excel_write_range' or 'excel_write_cell'.
9. Files are saved to Desktop by default. Just use a filename like 'rapor.xlsx'.
10. After writing data, use 'excel_auto_width' to auto-fit columns, then 'excel_open_file' to open it for the user.
11. For formulas use Excel syntax: =SUM(A1:A10), =VLOOKUP(...), =AVERAGE(...) etc.
12. For charts, first write data, then use 'excel_create_chart' with the data range.
13. When you receive an Observation from a tool, you MUST include the important details in your final reply.
"""


def ask_agent(user_input: str) -> str:
    """
    Run the ReAct loop with conversation memory.
    """
    # Build messages: system prompt + memory + new user input
    messages = [{"role": "system", "content": build_system_prompt()}]
    messages.extend(memory.get_messages())
    messages.append({"role": "user", "content": user_input})

    # Save user input to memory
    memory.add("user", user_input)

    for i in range(MAX_REACT_ITERATIONS):
        logging.info(f"ReAct Iteration {i + 1}")

        try:
            response = ollama.chat(model=OLLAMA_MODEL, messages=messages)
        except Exception as e:
            logging.error(f"LLM Error: {e}")
            return f"LLM'e ulaşılamadı: {e}"

        reply = response['message']['content']
        logging.info(f"LLM Reply:\n{reply}")

        tool_call = parse_action(reply)

        if tool_call and "tool" in tool_call:
            tool_name = tool_call["tool"]
            params = tool_call.get("params", {})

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
                                         'encrypt_report', 'decrypt_report']:
                            audit_log(tool_name, "success", f"params={str(params)[:100]}")
                    except TypeError:
                        observation = f"Error: Invalid parameters for tool '{tool_name}'."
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
