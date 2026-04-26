import json
import logging
import os
import psutil
import subprocess
import ollama
import hashlib
import pandas as pd
from cryptography.fernet import Fernet
from datetime import datetime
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
PIN_HASH = os.getenv("PIN_HASH", "03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4") # default '1234'
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")

# Global Security State
CURRENT_ROLE = 'viewer'
IS_AUTHENTICATED = False

def audit_log(action: str, status: str, reason: str = ""):
    """Log sensitive actions for audit trail."""
    log_file = os.path.join(LOG_DIR, "audit.log")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    entry = f"[{timestamp}] USER={CURRENT_ROLE} ACTION={action} STATUS={status} {reason}\n"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(entry)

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
            if len(procs) >= 20: break
            procs.append({'pid': p.info['pid'], 'name': p.info['name'], 'cpu_percent': p.info['cpu_percent']})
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
        # Fallback for hallucinated paths
        if not os.path.exists(path):
            fallback_path = os.path.join("data", os.path.basename(path))
            if os.path.exists(fallback_path):
                path = fallback_path
            else:
                return f"Error: File '{path}' not found."
                
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return str(content[:1000]) # truncated
    except Exception as e:
        return f"Error reading file {path}: {e}"

def write_file(path: str, content: str) -> str:
    """Append or overwrite file."""
    try:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"File '{path}' updated."
    except Exception as e:
        return f"Error modifying file {path}: {e}"

def run_command(cmd: str) -> str:
    """Execute a whitelisted shell command."""
    safe_commands = ['dir', 'tasklist', 'ipconfig', 'echo', 'python']
    base_cmd = cmd.split()[0].lower()
    
    if base_cmd not in safe_commands:
        return f"Bu komut güvenlik politikası nedeniyle engellendi: '{base_cmd}'"
        
    try:
        logging.info(f"Executing command: {cmd}")
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return result.stdout[:1000] # truncate
    except Exception as e:
        return f"Error executing command: {e}"

def analyze_transactions(file_path: str) -> str:
    """Analyze transactions from a CSV/Excel file for fraud detection."""
    try:
        # Fallback to local data folder if model hallucinates absolute desktop paths
        if not os.path.exists(file_path):
            fallback_path = os.path.join("data", os.path.basename(file_path))
            if os.path.exists(fallback_path):
                file_path = fallback_path
            else:
                return f"Error: File '{file_path}' not found."
        
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.endswith('.xlsx'):
            df = pd.read_excel(file_path)
        else:
            return "Error: Unsupported file format. Use CSV or Excel."
        
        required_cols = ['date', 'account_id', 'transaction_type', 'merchant', 'category', 'amount', 'currency', 'country', 'channel']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            return f"Error: Eksik kolonlar var: {', '.join(missing_cols)}"
        
        avg_amount = df['amount'].mean()
        risk_scores = []
        suspicious_count = 0
        
        for _, row in df.iterrows():
            score = 0
            if row['amount'] > avg_amount * 3:
                score += 30
            if row['category'] in ['Crypto', 'Gambling']:
                score += 40
            if row['country'] != 'Turkey':
                score += 20
            
            # 0–30 normal, 31–60 dikkat, 61–100 suspicious
            score = min(score, 100)
            risk_scores.append(score)
            if score > 60:
                suspicious_count += 1
                
        df['risk_score'] = risk_scores
        total = len(df)
        
        suspicious_df = df[df['risk_score'] > 60]
        
        summary = (
            f"Analiz Tamamlandı:\n"
            f"- Toplam İşlem: {total}\n"
            f"- Şüpheli İşlem: {suspicious_count}\n"
        )
        
        if suspicious_count > 0:
            summary += "\nŞüpheli İşlem Detayları:\n"
            for _, row in suspicious_df.iterrows():
                summary += f"- {row['date']} | {row['merchant']} ({row['category']}) | {row['amount']} {row['currency']} | Risk Puanı: {row['risk_score']}\n"
                
        return summary
    except Exception as e:
        return f"Error analyzing transactions: {e}"

def encrypt_report(content: str, output_path: str) -> str:
    """Encrypt content and save to file."""
    try:
        if not ENCRYPTION_KEY:
            return "Error: ENCRYPTION_KEY is not set in .env"
        f = Fernet(ENCRYPTION_KEY.encode('utf-8'))
        encrypted_data = f.encrypt(content.encode('utf-8'))
        with open(output_path, 'wb') as file:
            file.write(encrypted_data)
        return f"Report successfully encrypted and saved to {output_path}"
    except Exception as e:
        return f"Error encrypting report: {e}"

def decrypt_report(file_path: str) -> str:
    """Read and decrypt an encrypted file."""
    try:
        if not ENCRYPTION_KEY:
            return "Error: ENCRYPTION_KEY is not set in .env"
        if not os.path.exists(file_path):
            return f"Error: File '{file_path}' not found."
            
        f = Fernet(ENCRYPTION_KEY.encode('utf-8'))
        with open(file_path, 'rb') as file:
            encrypted_data = file.read()
        decrypted_data = f.decrypt(encrypted_data).decode('utf-8')
        return f"Decrypted Content:\n{decrypted_data[:1000]}"
    except Exception as e:
        return f"Error decrypting report: {e}"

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
        "description": "Run a whitelisted shell command (dir, tasklist, ipconfig, echo).",
        "params": {"cmd": "string"}
    },
    {
        "name": "analyze_transactions",
        "description": "Analyze transactions from a CSV file for fraud detection.",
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

# ================= AGENT LOOP =================

def parse_action(response_text: str) -> dict:
    """Hack parser to extract JSON from the LLM output if present."""
    try:
        start = response_text.find('{')
        if start == -1: return None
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
    except: pass
    return None

def check_rbac_and_auth(tool_name: str) -> str:
    """Check RBAC and enforce PIN authentication."""
    global IS_AUTHENTICATED
    
    SENSITIVE_TOOLS = ['run_command', 'close_application', 'analyze_transactions', 'decrypt_report', 'encrypt_report']
    ADMIN_TOOLS = ['run_command', 'close_application', 'decrypt_report']
    ANALYST_TOOLS = ['analyze_transactions', 'encrypt_report']
    
    # Check Role
    if tool_name in ADMIN_TOOLS and CURRENT_ROLE != 'admin':
        audit_log(tool_name, "denied", "insufficient_role")
        return "Yetkiniz bu işlemi gerçekleştirmek için yeterli değil. Gerekli rol: admin."
    
    if tool_name in ANALYST_TOOLS and CURRENT_ROLE not in ['analyst', 'admin']:
        audit_log(tool_name, "denied", "insufficient_role")
        return "Yetkiniz bu işlemi gerçekleştirmek için yeterli değil. Gerekli rol: analyst veya admin."
        
    # Check Authentication
    if tool_name in SENSITIVE_TOOLS and not IS_AUTHENTICATED:
        print(f"\n[Güvenlik Uyarı] '{tool_name}' aracı hassas veri veya sistem komutu içeriyor.")
        pin = input("Devam etmek için PIN girin: ")
        if hashlib.sha256(pin.encode()).hexdigest() == PIN_HASH:
            IS_AUTHENTICATED = True
            print("[✓] Yetkilendirme başarılı.")
            audit_log(tool_name, "auth_success")
        else:
            audit_log(tool_name, "denied", "invalid_pin")
            return "Hata: Geçersiz PIN. İşlem reddedildi."
            
    return None # OK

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
4. If a tool fails due to permissions or errors, explain it to the user.
5. The default sample data is located at the relative path: data/sample_transactions.csv
6. To analyze transactions, ALWAYS use the 'analyze_transactions' tool. Do NOT use 'read_file' for transaction analysis.
7. Use relative paths exactly as provided. NEVER invent absolute paths like C:/Users/...
"""

    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_input}
    ]
    
    max_iterations = 10
    
    for i in range(max_iterations):
        logging.info(f"ReAct Iteration {i+1}")
        try:
            response = ollama.chat(model=OLLAMA_MODEL, messages=messages)
        except Exception as e:
            logging.error(f"LLM Error: {e}")
            return f"I failed to reach the LLM: {e}"
        
        reply = response['message']['content']
        logging.info(f"LLM Reply:\n{reply}")
        
        tool_call = parse_action(reply)
        
        if tool_call and "tool" in tool_call:
            tool_name = tool_call["tool"]
            params = tool_call.get("params", {})
            
            print(f"[*] Agent invoked tool '{tool_name}' with {params}")
            
            # Security Check
            sec_error = check_rbac_and_auth(tool_name)
            if sec_error:
                observation = sec_error
                print(f"[!] {sec_error}")
            else:
                # Execute tool
                if tool_name in TOOLS:
                    try:
                        observation = TOOLS[tool_name](**params)
                        if tool_name in ['run_command', 'analyze_transactions', 'encrypt_report', 'decrypt_report']:
                            audit_log(tool_name, "success", f"params={str(params)[:100]}")
                    except TypeError:
                        observation = f"Error: Invalid parameters for tool '{tool_name}'."
                        audit_log(tool_name, "error", "invalid_params")
                else:
                    observation = f"Error: Tool '{tool_name}' not found."
                
            logging.info(f"Observation: {observation}")
            
            messages.append({'role': 'assistant', 'content': reply})
            messages.append({'role': 'user', 'content': f"Observation: {observation}"})
        else:
            return reply

    return "Task stopped: Reached maximum 10 ReAct iterations."

def login_prompt():
    global CURRENT_ROLE
    print("\n=== Windows AI Agent (FinTech Edition) ===")
    print("Mevcut Roller: 1-viewer, 2-analyst, 3-admin")
    while True:
        choice = input("Lütfen rolünüzü seçin (1/2/3): ")
        if choice == '1':
            CURRENT_ROLE = 'viewer'
            break
        elif choice == '2':
            CURRENT_ROLE = 'analyst'
            break
        elif choice == '3':
            CURRENT_ROLE = 'admin'
            break
        else:
            print("Geçersiz seçim.")
    print(f"Hoş geldiniz. Rolünüz: {CURRENT_ROLE.upper()}\n")

if __name__ == '__main__':
    login_prompt()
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
