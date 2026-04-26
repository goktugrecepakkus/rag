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
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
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
    }
]
