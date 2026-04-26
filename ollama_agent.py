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

# Pick the model from env, fallback to llama3.2
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

def get_system_info() -> dict:
    """Read CPU, RAM, and Disk percentage info."""
    try:
        info = {
            'cpu_pct': psutil.cpu_percent(interval=1),
            'ram_pct': psutil.virtual_memory().percent,
            'disk_pct': psutil.disk_usage('/').percent,
        }
        logging.info(f"Retrieved system info: {info}")
        return info
    except Exception as e:
        logging.error(f"Failed to retrieve system info: {e}")
        return {"error": str(e)}

def run_windows_command(cmd: str) -> str:
    """Run a safe windows command via subprocess."""
    safe_commands = ['dir', 'tasklist', 'ipconfig']
    base_cmd = cmd.split()[0].lower()
    
    if base_cmd not in safe_commands:
        msg = f"Command '{base_cmd}' is not in the safe list."
        logging.warning(msg)
        return msg
        
    try:
        logging.info(f"Executing command: {cmd}")
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return result.stdout[:1000] # truncate long outputs
    except Exception as e:
        logging.error(f"Command execution failed: {e}")
        return str(e)

def ask_agent(user_input: str) -> str:
    """Send user input and system context to Ollama."""
    info = get_system_info()
    system_prompt = 'You are a helpful Windows assistant with FinTech expertise. Use the provided system status context if relevant.'
    user_prompt = f'System status: {info}\nUser: {user_input}'
    
    logging.info(f"Sending prompt to local LLM: {OLLAMA_MODEL}")
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt}
            ]
        )
        agent_reply = response['message']['content']
        logging.info("Received reply from LLM successfully.")
        return agent_reply
    except Exception as e:
        logging.error(f"LLM communication error: {e}")
        return "I encountered an error connecting to the LLM. Are you sure Ollama is running?"

if __name__ == '__main__':
    print("Welcome to the Windows AI Agent (FinTech Edition).")
    print("Type 'exit' or 'quit' to terminate.")
    while True:
        try:
            user_input = input('You: ')
            if user_input.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
            
            print("Agent is thinking...")
            reply = ask_agent(user_input)
            print(f"Agent: {reply}\n")
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
