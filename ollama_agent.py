import json
import logging
import os
import psutil
import subprocess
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

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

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

def open_application(name: str) -> str:
    """Launch an application."""
    try:
        logging.info(f"Opening application: {name}")
        # Use Windows 'start' command to resolve apps like Excel automatically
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
    """Read file contents."""
    try:
        if not os.path.exists(path):
            return f"Error: File '{path}' not found."
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return str(content[:1000]) # truncated
    except Exception as e:
        return f"Error reading file {path}: {e}"

def write_file(path: str, content: str) -> str:
    """Append or overwrite file (simplified to overwrite)."""
    try:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"File '{path}' updated."
    except Exception as e:
        return f"Error modifying file {path}: {e}"

def run_command(cmd: str) -> str:
    """Execute a whitelisted shell command."""
    safe_commands = ['dir', 'tasklist', 'ipconfig', 'echo']
    base_cmd = cmd.split()[0].lower()
    
    if base_cmd not in safe_commands:
        return f"Command '{base_cmd}' is not in the safe whitelist."
        
    try:
        logging.info(f"Executing command: {cmd}")
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return result.stdout[:1000] # truncate
    except Exception as e:
        return f"Error executing command: {e}"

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
        "description": "Create a new file with optional content.",
        "params": {"path": "string", "content": "string (default empty)"}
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
        "description": "Run a whitelisted shell command (dir, tasklist, ipconfig, echo).",
        "params": {"cmd": "string"}
    }
]

# ================= AGENT LOOP =================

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

def ask_agent(user_input: str) -> str:
    """Implement ReAct loop."""
    system_prompt = f"""You are a helpful Windows assistant with FinTech expertise.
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
4. When opening applications (Excel, Notepad, etc.), just use their simple short names (e.g., 'excel', 'notepad', 'calc').
"""

    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_input}
    ]
    
    max_iterations = 10
    
    for i in range(max_iterations):
        logging.info(f"ReAct Iteration {i+1}")
        try:
            response = ollama.chat(
                model=OLLAMA_MODEL,
                messages=messages
            )
        except Exception as e:
            logging.error(f"LLM Error: {e}")
            return f"I failed to reach the LLM: {e}"
        
        reply = response['message']['content']
        logging.info(f"LLM Reply:\n{reply}")
        
        # Check if model wants to run a tool
        tool_call = parse_action(reply)
        
        if tool_call and "tool" in tool_call:
            tool_name = tool_call["tool"]
            params = tool_call.get("params", {})
            
            print(f"[*] Agent invoked tool '{tool_name}' with {params}")
            
            # Execute tool
            if tool_name in TOOLS:
                try:
                    observation = TOOLS[tool_name](**params)
                except TypeError:
                    observation = f"Error: Invalid parameters for tool '{tool_name}'."
            else:
                observation = f"Error: Tool '{tool_name}' not found."
                
            logging.info(f"Observation: {observation}")
            
            # Feed observation back to history
            # The model's intended action:
            messages.append({'role': 'assistant', 'content': reply})
            messages.append({'role': 'user', 'content': f"Observation: {observation}"})
        else:
            # Done!
            return reply

    return "Task stopped: Reached maximum 10 ReAct iterations."

if __name__ == '__main__':
    print("Welcome to the Windows AI Agent (FinTech Edition - ReAct Loop).")
    print("Type 'exit' or 'quit' to terminate.")
    while True:
        try:
            user_input = input('\nYou: ')
            if user_input.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
            
            print("Agent is thinking...\n")
            final_reply = ask_agent(user_input)
            print(f"Agent Final Answer:\n{final_reply}\n")
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
