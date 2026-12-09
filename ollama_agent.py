import json
import logging
import os
import psutil
import subprocess
from pathlib import Path
import time
import pandas as pd
import ollama
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "agent.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# ================= TOOLS =================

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
    """List running processes."""
    try:
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            if len(procs) >= 20: break  # limit to top 20 to avoid huge context
            procs.append({'pid': p.info['pid'], 'name': p.info['name'], 'cpu_percent': p.info['cpu_percent']})
        return json.dumps(procs)
    except Exception as e:
        return f"Error: {e}"

# Model-controlled paths are limited to a dedicated workspace.
WORKSPACE = Path(__file__).resolve().parent / "workspace"
WORKSPACE.mkdir(exist_ok=True)
APP_NAMES = {"notepad", "calc", "chrome", "excel", "code"}
TEXT_EXTENSIONS = {".txt", ".csv", ".md", ".json"}


def workspace_path(path: str) -> Path:
    root = WORKSPACE.resolve()
    if WORKSPACE.is_symlink() or root != WORKSPACE:
        raise ValueError("Workspace must not be a symbolic link or junction.")
    requested = Path(path)
    if requested.is_absolute() or requested.drive or any(
        part == ".." or ":" in part for part in requested.parts
    ):
        raise ValueError("Use a relative path inside the workspace.")
    target = (root / requested).resolve()
    if not target.is_relative_to(root) or target.suffix.lower() not in TEXT_EXTENSIONS:
        raise ValueError("Only text files inside the workspace are allowed.")
    return target


def approved_name(name: str) -> str:
    alias = name.lower().strip().removesuffix(".exe")
    if alias not in APP_NAMES:
        raise ValueError("Application is not approved.")
    return alias


def application_path(alias: str) -> Path:
    # Use fixed installation locations; do not search the current directory or PATH.
    system = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    program_dirs = [Path(os.environ.get(k, default)) for k, default in (
        ("ProgramFiles", r"C:\Program Files"),
        ("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    )]
    candidates = {
        "notepad": [system / "notepad.exe"],
        "calc": [system / "calc.exe"],
        "chrome": [p / "Google/Chrome/Application/chrome.exe" for p in program_dirs],
        "excel": [p / "Microsoft Office/root/Office16/EXCEL.EXE" for p in program_dirs],
        "code": [p / "Microsoft VS Code/Code.exe" for p in program_dirs],
    }
    for candidate in candidates[alias]:
        if candidate.is_file():
            return candidate
    raise ValueError("Approved application is not installed in a supported location.")


def open_application(name: str) -> str:
    try:
        alias = approved_name(name)
        executable = application_path(alias)
        subprocess.Popen([str(executable)], shell=False)
        return f"Application '{alias}' launched."
    except (ValueError, OSError) as e:
        return f"Unable to open application: {e}"


def close_application(name: str) -> str:
    try:
        alias = approved_name(name)
        executable = application_path(alias).resolve()
        terminated = 0
        for process in psutil.process_iter(["exe"]):
            try:
                if process.info["exe"] and Path(process.info["exe"]).resolve() == executable:
                    process.terminate()
                    terminated += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return f"Terminated {terminated} approved process(es)."
    except (ValueError, OSError) as e:
        return f"Unable to close application: {e}"


def create_file(path: str, content: str = "") -> str:
    try:
        target = workspace_path(path)
        with target.open("x", encoding="utf-8") as file:
            file.write(content)
        return "File created in workspace."
    except (ValueError, OSError) as e:
        return f"Unable to create file: {e}"


def read_file(path: str) -> str:
    try:
        with workspace_path(path).open("r", encoding="utf-8") as file:
            return file.read(1000)
    except (ValueError, OSError) as e:
        return f"Unable to read file: {e}"


def write_file(path: str, content: str) -> str:
    try:
        target = workspace_path(path)
        with target.open("r+", encoding="utf-8") as file:
            file.write(content)
            file.truncate()
        return "Workspace file updated."
    except (ValueError, OSError) as e:
        return f"Unable to update file: {e}"


def run_command(cmd: str) -> str:
    """Run a fixed diagnostic operation, never a model-supplied shell command."""
    command = cmd.strip().lower()
    if command == "dir":
        return "\n".join(sorted(p.name for p in WORKSPACE.iterdir()))[:1000]
    if command not in {"tasklist", "ipconfig"}:
        return "Security error: unsupported diagnostic operation."
    system = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    try:
        result = subprocess.run(
            [str(system / (command + ".exe"))],
            shell=False, capture_output=True, text=True, timeout=10,
            errors="replace",
        )
        return result.stdout[:1000]
    except (OSError, subprocess.SubprocessError) as e:
        return f"Diagnostic failed: {e}"


def analyze_transactions(file_path: str) -> str:
    """Read a CSV file, sum up spending by category."""
    try:
        target = (Path(__file__).resolve().parent / "transactions.csv"
                  if file_path == "transactions.csv" else workspace_path(file_path))
        if target.suffix.lower() != ".csv":
            return "Only CSV files are supported."
        df = pd.read_csv(target)
        if 'Category' not in df.columns or 'Amount' not in df.columns:
            return "Error: CSV must contain 'Category' and 'Amount' columns."
        summary = df.groupby('Category')['Amount'].sum().to_dict()
        total_spending = sum(summary.values())
        budget = 200.0  # Mock budget
        alert = "BUDGET EXCEEDED!" if total_spending > budget else "Within budget."
        
        report = f"Total Spending: ${total_spending:.2f} ({alert})\n"
        for cat, amt in summary.items():
            report += f"- {cat}: ${amt:.2f}\n"
        return report
    except Exception as e:
        return f"Error analyzing transactions: {e}"

# Tool dispatch table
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
        "params": {"name": "string (app executable or alias)"}
    },
    {
        "name": "close_application",
        "description": "Terminate a process by name.",
        "params": {"name": "string (e.g. notepad.exe)"}
    },
    {
        "name": "create_file",
        "description": "Create a new text file in the workspace.",
        "params": {"path": "string", "content": "string (default empty)"}
    },
    {
        "name": "read_file",
        "description": "Read a text file in the workspace, up to 1000 chars.",
        "params": {"path": "string"}
    },
    {
        "name": "write_file",
        "description": "Overwrite an existing text file in the workspace.",
        "params": {"path": "string", "content": "string"}
    },
    {
        "name": "run_command",
        "description": "Run a fixed diagnostic operation (dir, tasklist, ipconfig), without arguments.",
        "params": {"cmd": "string"}
    },
    {
        "name": "analyze_transactions",
        "description": "Analyze a financial transactions CSV file. Returns spending summary by category.",
        "params": {"file_path": "string (path to the csv)"}
    }
]

# ================= AGENT LOOP =================

def cli_confirm(action_desc: str) -> bool:
    """Default CLI prompt for user approval of risky actions."""
    ans = input(f"\n[SECURITY WARNING] The agent wants to {action_desc}. Allow? (y/n): ")
    return ans.lower().startswith('y')

# Global callback, can be overridden by GUI
CONFIRM_CALLBACK = cli_confirm

def parse_action(response_text: str) -> dict:
    """Hack parser to extract JSON from the LLM output if present."""
    try:
        start = response_text.find('{')
        if start == -1:
            return None
            
        count = 0
        end = -1
        for i in range(start, len(response_text)):
            if response_text[i] == '{': count += 1
            elif response_text[i] == '}': count -= 1
            if count == 0:
                end = i
                break
                
        if end != -1:
            json_str = response_text[start:end+1]
            return json.loads(json_str)
    except:
        pass
    return None

def ask_agent(user_input: str, messages: list) -> str:
    """Implement ReAct loop with persistent conversation history."""
    if not messages:
        system_prompt = f"""You are a helpful Windows assistant with FinTech expertise.
You act as a Personal Finance Agent and OS automation bot.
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
"""
        messages.append({'role': 'system', 'content': system_prompt})

    messages.append({'role': 'user', 'content': user_input})
    
    max_iterations = 10
    
    for i in range(max_iterations):
        logging.info(f"ReAct Iteration {i+1}")
        
        # Fault Tolerance: Retry loop for LLM calls
        response = None
        for attempt in range(3):
            try:
                response = ollama.chat(
                    model=OLLAMA_MODEL,
                    messages=messages
                )
                break
            except Exception as e:
                logging.error(f"LLM Error on attempt {attempt+1}: {e}")
                time.sleep(2)
                
        if not response:
            return "Task stopped: Failed to reach the LLM after multiple attempts."
        
        reply = response['message']['content']
        logging.info("Model response received")
        
        # Check if model wants to run a tool
        tool_call = parse_action(reply)
        
        if tool_call and "tool" in tool_call:
            tool_name = tool_call["tool"]
            params = tool_call.get("params", {})
            
            print(f"[*] Agent invoked tool '{tool_name}'")
            
            if not isinstance(tool_name, str) or not isinstance(params, dict):
                return "Task stopped: invalid tool request."

            # Security Layer: Intercept risky operations
            risky_tools = ['open_application', 'close_application', 'write_file', 'create_file', 'read_file', 'analyze_transactions', 'run_command']
            if tool_name in risky_tools:
                allowed = CONFIRM_CALLBACK(f"execute '{tool_name}' with parameters {params}")
                if not allowed:
                    observation = f"Security Error: User denied permission to execute {tool_name}."
                    logging.warning(f"Action denied by user: {tool_name}")
                    messages.append({'role': 'assistant', 'content': reply})
                    messages.append({'role': 'user', 'content': f"Observation: {observation}"})
                    continue
            
            # Execute tool
            if tool_name in TOOLS:
                try:
                    observation = TOOLS[tool_name](**params)
                except TypeError:
                    observation = f"Error: Invalid parameters for tool '{tool_name}'."
            else:
                observation = f"Error: Tool '{tool_name}' not found."
                
            logging.info("Tool execution completed: %s", tool_name)
            
            # Feed observation back to history
            messages.append({'role': 'assistant', 'content': reply})
            messages.append({'role': 'user', 'content': f"Observation: {observation}"})
        else:
            # Done! Add final reply to history
            messages.append({'role': 'assistant', 'content': reply})
            return reply

    return "Task stopped: Reached maximum 10 ReAct iterations."

if __name__ == '__main__':
    print("Welcome to the Windows AI Agent (FinTech Edition - ReAct Loop).")
    print("Type 'exit' or 'quit' to terminate.")
    
    conversation_history = []
    
    while True:
        try:
            user_input = input('\nYou: ')
            if user_input.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
            
            print("Agent is thinking...\n")
            final_reply = ask_agent(user_input, conversation_history)
            print(f"Agent Final Answer:\n{final_reply}\n")
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
