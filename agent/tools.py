"""
Tool definitions and dispatch table for the Windows AI Agent.
"""
import json
import os
import logging
import subprocess
import psutil

from config import LOG_DIR, SAFE_COMMANDS, DATA_DIR
from agent.security import audit_log, encrypt_report, decrypt_report
from agent.fraud import analyze_transactions
from agent.excel_tools import (
    get_excel_columns, excel_vlookup, excel_summary, excel_filter, excel_aggregate,
    excel_create_workbook, excel_write_cell, excel_write_range, excel_read_cell,
    excel_read_range, excel_add_sheet, excel_list_sheets, excel_delete_sheet,
    excel_format_cell, excel_set_formula, excel_auto_width, excel_create_chart,
    excel_add_table, excel_open_file,
)
from agent.gui_tools import (
    mouse_click, mouse_move, mouse_drag, mouse_scroll, get_mouse_position,
    keyboard_type, keyboard_hotkey, keyboard_press, clipboard_copy, clipboard_paste,
    find_window, focus_window, take_screenshot, get_screen_size,
    copy_image_to_clipboard, ask_chatgpt_ui, send_screenshot_to_chatgpt,
    list_open_windows
)
from agent.crypto_tools import get_crypto_price, get_crypto_portfolio_value
from agent.trading_tools import execute_trade_gui, get_open_positions, close_position


# ─── System Tools ─────────────────────────────────────────────────

def get_system_info() -> str:
    """Read CPU, RAM, and Disk percentage info."""
    try:
        info = {
            'cpu_pct': psutil.cpu_percent(interval=1),
            'ram_pct': psutil.virtual_memory().percent,
            'disk_pct': psutil.disk_usage('/').percent,
        }
        return json.dumps(info)
    except Exception as e:
        return f"Error: {e}"


def list_processes() -> str:
    """List running processes (top 20 by CPU)."""
    try:
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            if len(procs) >= 20:
                break
            procs.append({
                'pid': p.info['pid'],
                'name': p.info['name'],
                'cpu_percent': p.info['cpu_percent']
            })
        return json.dumps(procs)
    except Exception as e:
        return f"Error: {e}"


def open_application(name: str) -> str:
    """Launch an application."""
    try:
        logging.info(f"Opening application: {name}")
        name_lower = name.lower()
        if name_lower == 'excel':
            import base64
            script = "$excel = New-Object -ComObject Excel.Application; $excel.Visible = $true; $null = $excel.Workbooks.Add()"
            encoded = base64.b64encode(script.encode('utf-16le')).decode('utf-8')
            cmd = f"powershell -EncodedCommand {encoded}"
            subprocess.Popen(cmd, shell=True)
            return "Application 'excel' launched successfully with a blank workbook."
            
        if 'metatrader' in name_lower or 'mt5' in name_lower:
            # MT5 is not in PATH — do the Start Menu keyboard fallback automatically
            import time
            keyboard_hotkey('win')
            time.sleep(1.2)
            keyboard_type('MetaTrader 5')
            time.sleep(0.8)
            keyboard_press('enter')
            time.sleep(10)  # MT5 needs ~10s to fully load its main window
            return "MetaTrader 5 Start Menu üzerinden açıldı, 10 saniye beklendi."
            
        cmd = f"start {name}" if not name.startswith("start") else name
        subprocess.Popen(cmd, shell=True)
        return f"Application '{name}' launched successfully."
    except Exception as e:
        return f"Error launching {name}: {e}"


def close_application(name: str) -> str:
    """Terminate a process by name."""
    try:
        logging.info(f"Closing application: {name}")
        terminated = 0
        for p in psutil.process_iter(['name']):
            if p.info['name'] and name.lower() in p.info['name'].lower():
                p.terminate()
                terminated += 1
        return f"Terminated {terminated} process(es) matching '{name}'."
    except Exception as e:
        return f"Error closing {name}: {e}"


# ─── File Tools ───────────────────────────────────────────────────

def create_file(path: str, content: str = "") -> str:
    """Write a new file."""
    try:
        if os.path.exists(path):
            return f"Error: File '{path}' already exists."
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"File '{path}' created."
    except Exception as e:
        return f"Error creating file {path}: {e}"


def read_file(path: str) -> str:
    """Read file contents (truncated to 1000 chars)."""
    try:
        if not os.path.exists(path):
            fallback_path = os.path.join(DATA_DIR, os.path.basename(path))
            if os.path.exists(fallback_path):
                path = fallback_path
            else:
                return f"Error: File '{path}' not found."
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return str(content[:1000])
    except Exception as e:
        return f"Error reading file {path}: {e}"


def write_file(path: str, content: str) -> str:
    """Overwrite text into a file."""
    try:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"File '{path}' updated."
    except Exception as e:
        return f"Error modifying file {path}: {e}"


def run_command(cmd: str) -> str:
    """Execute a whitelisted shell command."""
    base_cmd = cmd.split()[0].lower()

    if base_cmd not in SAFE_COMMANDS:
        audit_log("run_command", "blocked", f"cmd={base_cmd}")
        return f"Bu komut güvenlik politikası nedeniyle engellendi: '{base_cmd}'"

    try:
        logging.info(f"Executing command: {cmd}")
        result = subprocess.run(cmd, shell=True, capture_output=True, timeout=10,
                               encoding='utf-8', errors='ignore')
        audit_log("run_command", "success", f"cmd={cmd[:80]}")
        return result.stdout[:1000]
    except Exception as e:
        return f"Error executing command: {e}"


# ─── Dispatch Table ──────────────────────────────────────────────

TOOLS = {
    "get_system_info": get_system_info,
    "list_processes": list_processes,
    "open_application": open_application,
    "close_application": close_application,
    "create_file": create_file,
    "read_file": read_file,
    "write_file": write_file,
    "run_command": run_command,
    "analyze_transactions": analyze_transactions,
    "encrypt_report": encrypt_report,
    "decrypt_report": decrypt_report,
    # ─── Excel Tools ──────────────────────────────────────────
    "get_excel_columns": get_excel_columns,
    "excel_vlookup": excel_vlookup,
    "excel_summary": excel_summary,
    "excel_filter": excel_filter,
    "excel_aggregate": excel_aggregate,
    "excel_create_workbook": excel_create_workbook,
    "excel_write_cell": excel_write_cell,
    "excel_write_range": excel_write_range,
    "excel_read_cell": excel_read_cell,
    "excel_read_range": excel_read_range,
    "excel_add_sheet": excel_add_sheet,
    "excel_list_sheets": excel_list_sheets,
    "excel_delete_sheet": excel_delete_sheet,
    "excel_format_cell": excel_format_cell,
    "excel_set_formula": excel_set_formula,
    "excel_auto_width": excel_auto_width,
    "excel_create_chart": excel_create_chart,
    "excel_add_table": excel_add_table,
    "excel_open_file": excel_open_file,
    # ─── GUI Tools ────────────────────────────────────────────
    "mouse_click": mouse_click,
    "mouse_move": mouse_move,
    "mouse_drag": mouse_drag,
    "mouse_scroll": mouse_scroll,
    "get_mouse_position": get_mouse_position,
    "keyboard_type": keyboard_type,
    "keyboard_hotkey": keyboard_hotkey,
    "keyboard_press": keyboard_press,
    "clipboard_copy": clipboard_copy,
    "clipboard_paste": clipboard_paste,
    "find_window": find_window,
    "focus_window": focus_window,
    "take_screenshot": take_screenshot,
    "get_screen_size": get_screen_size,
    "copy_image_to_clipboard": copy_image_to_clipboard,
    "ask_chatgpt_ui": ask_chatgpt_ui,
    "send_screenshot_to_chatgpt": send_screenshot_to_chatgpt,
    "list_open_windows": list_open_windows,
    # ─── Crypto & Trading Tools ───────────────────────────────
    "get_crypto_price": get_crypto_price,
    "get_crypto_portfolio_value": get_crypto_portfolio_value,
    "execute_trade_gui": execute_trade_gui,
    "get_open_positions": get_open_positions,
    "close_position": close_position,
}

TOOL_SCHEMA = [
    {
        "name": "get_system_info",
        "description": "Read CPU, RAM, and Disk info.",
        "params": {}
    },
    {
        "name": "list_processes",
        "description": "List running process names and PIDs.",
        "params": {}
    },
    {
        "name": "open_application",
        "description": "Launch an application (e.g. notepad, calc).",
        "params": {"name": "string"}
    },
    {
        "name": "close_application",
        "description": "Terminate a process by name.",
        "params": {"name": "string"}
    },
    {
        "name": "create_file",
        "description": "Create a new file with optional content.",
        "params": {"path": "string", "content": "string"}
    },
    {
        "name": "read_file",
        "description": "Read text from a file. Truncated to 1000 chars.",
        "params": {"path": "string"}
    },
    {
        "name": "write_file",
        "description": "Overwrite text into an existing file.",
        "params": {"path": "string", "content": "string"}
    },
    {
        "name": "run_command",
        "description": "Run a whitelisted shell command (dir, tasklist, ipconfig, echo, python, systeminfo, hostname, whoami).",
        "params": {"cmd": "string"}
    },
    {
        "name": "analyze_transactions",
        "description": "Analyze transactions from a CSV file for fraud detection. Uses advanced rule-based scoring.",
        "params": {"file_path": "string"}
    },
    {
        "name": "encrypt_report",
        "description": "Encrypt a summary report and save to file.",
        "params": {"content": "string", "output_path": "string"}
    },
    {
        "name": "decrypt_report",
        "description": "Decrypt and read an encrypted report.",
        "params": {"file_path": "string"}
    },
    # ─── Excel Tools Schema ────────────────────────────────────
    {"name": "get_excel_columns", "description": "Get column headers from an Excel/CSV file.", "params": {"file_path": "string"}},
    {"name": "excel_vlookup", "description": "VLOOKUP: search a value in one column and return the corresponding value from another column.", "params": {"file_path": "string", "lookup_value": "string", "lookup_column": "string", "target_column": "string"}},
    {"name": "excel_summary", "description": "Get summary stats of an Excel/CSV file (row count, columns, null values).", "params": {"file_path": "string"}},
    {"name": "excel_filter", "description": "Filter data by column with operators (==, >, <, >=, <=, contains).", "params": {"file_path": "string", "filter_column": "string", "operator": "string", "filter_value": "string"}},
    {"name": "excel_aggregate", "description": "Group data and aggregate (sum, mean, count).", "params": {"file_path": "string", "group_by_column": "string", "aggregate_column": "string", "agg_function": "string"}},
    {"name": "excel_create_workbook", "description": "Create a new blank .xlsx file on the Desktop.", "params": {"file_path": "string", "sheet_name": "string"}},
    {"name": "excel_write_cell", "description": "Write a value to a specific cell (e.g. A1, B3).", "params": {"file_path": "string", "sheet": "string", "cell": "string", "value": "string"}},
    {"name": "excel_write_range", "description": "Write 2D data (JSON array of arrays) starting from a cell.", "params": {"file_path": "string", "sheet": "string", "start_cell": "string", "data": "string (JSON array of arrays)"}},
    {"name": "excel_read_cell", "description": "Read the value of a specific cell.", "params": {"file_path": "string", "sheet": "string", "cell": "string"}},
    {"name": "excel_read_range", "description": "Read data from a cell range (e.g. A1:C5) as JSON.", "params": {"file_path": "string", "sheet": "string", "start_cell": "string", "end_cell": "string"}},
    {"name": "excel_add_sheet", "description": "Add a new sheet to an existing workbook.", "params": {"file_path": "string", "sheet_name": "string"}},
    {"name": "excel_list_sheets", "description": "List all sheet names in a workbook.", "params": {"file_path": "string"}},
    {"name": "excel_delete_sheet", "description": "Delete a sheet from a workbook.", "params": {"file_path": "string", "sheet_name": "string"}},
    {"name": "excel_format_cell", "description": "Format a cell (bold, font_color as hex e.g. FF0000, bg_color, font_size).", "params": {"file_path": "string", "sheet": "string", "cell": "string", "bold": "string", "font_color": "string", "bg_color": "string", "font_size": "string"}},
    {"name": "excel_set_formula", "description": "Write an Excel formula to a cell (e.g. =SUM(A1:A10)).", "params": {"file_path": "string", "sheet": "string", "cell": "string", "formula": "string"}},
    {"name": "excel_auto_width", "description": "Auto-adjust column widths to fit content.", "params": {"file_path": "string", "sheet": "string"}},
    {"name": "excel_create_chart", "description": "Create a chart (bar, line, pie) from a data range like A1:B5.", "params": {"file_path": "string", "sheet": "string", "chart_type": "string", "data_range": "string", "title": "string"}},
    {"name": "excel_add_table", "description": "Apply Excel table styling to a data range.", "params": {"file_path": "string", "sheet": "string", "start_cell": "string", "end_cell": "string", "table_name": "string"}},
    {"name": "excel_open_file", "description": "Open an .xlsx file in Excel application.", "params": {"file_path": "string"}},
    # ─── GUI Tools Schema ──────────────────────────────────────
    {"name": "mouse_click", "description": "Click the mouse at coordinates.", "params": {"x": "integer", "y": "integer", "button": "string", "clicks": "integer"}},
    {"name": "mouse_move", "description": "Move mouse to coordinates.", "params": {"x": "integer", "y": "integer", "duration": "float"}},
    {"name": "mouse_drag", "description": "Drag mouse to coordinates.", "params": {"x": "integer", "y": "integer", "duration": "float"}},
    {"name": "mouse_scroll", "description": "Scroll mouse wheel.", "params": {"clicks": "integer"}},
    {"name": "get_mouse_position", "description": "Get current mouse x,y.", "params": {}},
    {"name": "keyboard_type", "description": "Type text string.", "params": {"text": "string", "interval": "float"}},
    {"name": "keyboard_hotkey", "description": "Press hotkey combo (e.g. 'ctrl+c').", "params": {"keys": "string"}},
    {"name": "keyboard_press", "description": "Press single key (e.g. 'enter').", "params": {"key": "string"}},
    {"name": "clipboard_copy", "description": "Copy text to clipboard.", "params": {"text": "string"}},
    {"name": "clipboard_paste", "description": "Paste text from clipboard.", "params": {}},
    {"name": "find_window", "description": "Find window by title (returns bounds).", "params": {"title": "string"}},
    {"name": "focus_window", "description": "Bring window to foreground.", "params": {"title": "string"}},
    {"name": "take_screenshot", "description": "Take screenshot and save.", "params": {"save_path": "string"}},
    {"name": "get_screen_size", "description": "Get screen width and height.", "params": {}},
    {"name": "copy_image_to_clipboard", "description": "Copy an image file to clipboard for pasting.", "params": {"image_path": "string"}},
    {"name": "ask_chatgpt_ui", "description": "Send a text message to ChatGPT or Antigravity through the visible UI. Automatically finds window, clicks input, pastes, and sends. No coordinates needed.", "params": {"prompt": "string", "target_window": "string (default: ChatGPT)"}},
    {"name": "send_screenshot_to_chatgpt", "description": "Take a screenshot of current screen, then paste it into ChatGPT/Antigravity with an optional text prompt. Screenshot is taken BEFORE switching windows.", "params": {"prompt": "string (optional text to add)", "target_window": "string (default: ChatGPT)"}},
    {"name": "list_open_windows", "description": "List all open/visible windows with titles and positions. Use this to find correct window names.", "params": {}},
    # ─── Crypto & Trading Schema ───────────────────────────────
    {"name": "get_crypto_price", "description": "Get live price of a crypto symbol (e.g. BTCUSDT).", "params": {"symbol": "string"}},
    {"name": "get_crypto_portfolio_value", "description": "Calculate total value of a JSON portfolio.", "params": {"portfolio_json": "string"}},
    {"name": "execute_trade_gui", "description": "Execute a market order in MT5 via Python API. volume is lot size; amount is cash/notional amount such as 100 EUR.", "params": {"symbol": "string", "action": "string (buy or sell)", "volume": "string lot size, only when user explicitly says lot", "amount": "string optional cash/notional amount, e.g. 100"}},
    {"name": "get_open_positions", "description": "List all currently open MT5 positions with ticket, symbol, volume, profit.", "params": {}},
    {"name": "close_position", "description": "Close an open MT5 position by ticket number.", "params": {"ticket": "string"}},
]
