"""
Multi-Agent Orchestrator.
Analyzes user intent and routes to the appropriate sub-agent system prompt and tool schema.
"""
from agent.llm_providers import ask_llm
from config import AGENT_MODELS
import logging

# Define which tools belong to which agent
AGENT_TOOLS = {
    "SYSTEM": [
        "get_system_info", "list_processes", "open_application", "close_application", "run_command"
    ],
    "FILE": [
        "create_file", "read_file", "write_file", "open_application", "close_application"
    ],
    "GUI": [
        "mouse_click", "mouse_move", "mouse_drag", "mouse_scroll", "get_mouse_position",
        "keyboard_type", "keyboard_hotkey", "keyboard_press", "clipboard_copy", "clipboard_paste",
        "find_window", "focus_window", "take_screenshot", "get_screen_size",
        "open_application", "close_application",
        "copy_image_to_clipboard", "ask_chatgpt_ui", "send_screenshot_to_chatgpt",
        "list_open_windows"
    ],
    "FINTECH": [
        "analyze_transactions", "encrypt_report", "decrypt_report",
        "get_crypto_price", "get_crypto_portfolio_value",
        "execute_trade_gui", "get_open_positions", "close_position",
        "open_application",
    ],
    "EXCEL": [
        "get_excel_columns", "excel_vlookup", "excel_summary", "excel_filter", "excel_aggregate",
        "excel_create_workbook", "excel_write_cell", "excel_write_range", "excel_read_cell",
        "excel_read_range", "excel_add_sheet", "excel_list_sheets", "excel_delete_sheet",
        "excel_format_cell", "excel_set_formula", "excel_auto_width", "excel_create_chart",
        "excel_add_table", "excel_open_file"
    ]
}

def determine_agent(user_input: str) -> str:
    """
    Asks the LLM to classify the user's intent into one of the agent categories.
    """
    system_prompt = """You are a routing orchestrator. 
Analyze the user's request and reply with EXACTLY ONE of the following categories that best matches the intent:
- SYSTEM: CPU, RAM, processes, running shell commands, opening/closing apps (except MT5 trading).
- FILE: Reading, writing, or creating text files.
- GUI: Controlling the mouse, typing on keyboard, getting screenshots, finding windows, interacting with ChatGPT or Antigravity via UI.
- FINTECH: Fraud analysis, crypto prices, portfolio value, trading, MT5, encryption.
- EXCEL: Any operation related to Excel, CSV, data tables, charts, or VLOOKUP.
- GENERAL: Casual conversation, simple math, or general questions.

Respond ONLY with the category name (e.g., FINTECH, GUI). No other text.
"""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"User request: {user_input}"}
    ]
    
    orchestrator_model = AGENT_MODELS["ORCHESTRATOR"]
    response = ask_llm(messages, model=orchestrator_model).strip().upper()
    logging.info(f"Orchestrator ({orchestrator_model}) routed request to: {response}")
    
    # Validation
    valid_agents = list(AGENT_TOOLS.keys()) + ["GENERAL"]
    for agent in valid_agents:
        if agent in response:
            return agent
            
    return "GENERAL" # Fallback

def get_agent_schema(agent_name: str, full_schema: list) -> list:
    """
    Filter the full TOOL_SCHEMA to only include tools for the specific agent.
    """
    if agent_name == "GENERAL":
        allowed = ["get_system_info", "run_command", "open_application"]
    else:
        allowed = AGENT_TOOLS.get(agent_name, [])
        
    return [t for t in full_schema if t["name"] in allowed]
