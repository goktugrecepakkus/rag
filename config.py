"""
Centralized configuration and color utility functions for the Windows AI Agent.
"""
import os
import hashlib
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ─── Model & Paths ───
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower() # 'ollama' or 'deepseek'
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

# ─── Telegram Bot ───
TELEGRAM_TOKEN           = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_ALLOWED_CHAT_ID = os.getenv("TELEGRAM_ALLOWED_CHAT_ID", "")  # fallback default

# Per-agent model routing — each agent can use a different local Ollama model
AGENT_MODELS = {
    "ORCHESTRATOR": os.getenv("MODEL_ORCHESTRATOR", "llama3.2:3b"),
    "SYSTEM":       os.getenv("MODEL_SYSTEM",       "llama3.2:3b"),
    "FILE":         os.getenv("MODEL_FILE",         "llama3.2:3b"),
    "GUI":          os.getenv("MODEL_GUI",          OLLAMA_MODEL),
    "FINTECH":      os.getenv("MODEL_FINTECH",      OLLAMA_MODEL),
    "EXCEL":        os.getenv("MODEL_EXCEL",        OLLAMA_MODEL),
    "GENERAL":      os.getenv("MODEL_GENERAL",      "llama3.2:3b"),
}
GUI_FAILSAFE = os.getenv("GUI_FAILSAFE", "true").lower() in ("true", "1", "yes")

LOG_DIR = "logs"
DATA_DIR = "data"
DESKTOP_PATH = os.path.join(os.path.expanduser("~"), "Desktop")

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

# ─── Security Constants ───
# Default PIN '1234'
PIN_HASH = os.getenv(
    "PIN_HASH",
    "03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4"
)
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")

SAFE_COMMANDS = ['dir', 'tasklist', 'ipconfig', 'echo', 'python', 'systeminfo', 'hostname', 'whoami', 'calc', 'notepad', 'explorer']

SENSITIVE_TOOLS = [
    'run_command', 'close_application',
    'analyze_transactions', 'decrypt_report', 'encrypt_report',
]
ADMIN_TOOLS = ['run_command', 'close_application', 'decrypt_report', 'execute_trade_gui']
ANALYST_TOOLS = ['analyze_transactions', 'encrypt_report']

# ─── ReAct Settings ───
MAX_REACT_ITERATIONS = 10
CONVERSATION_MEMORY_SIZE = 20  # keep last N messages across turns

# ─── ANSI Color Codes ───
# Works on Windows 10+ (VT100 support) and all modern terminals.

class Colors:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"

    # Foreground
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"

    # Backgrounds
    BG_RED    = "\033[41m"
    BG_GREEN  = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE   = "\033[44m"

def _c(color: str, text: str) -> str:
    return f"{color}{text}{Colors.RESET}"

def _safe_print(text: str):
    """Print with fallback for Windows cp1254 encoding."""
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode('ascii', errors='replace').decode('ascii'))

def print_success(msg: str):
    _safe_print(_c(Colors.GREEN, f"  [+] {msg}"))

def print_error(msg: str):
    _safe_print(_c(Colors.RED, f"  [-] {msg}"))

def print_warning(msg: str):
    _safe_print(_c(Colors.YELLOW, f"  [!] {msg}"))

def print_info(msg: str):
    _safe_print(_c(Colors.CYAN, f"  [i] {msg}"))

def print_agent(msg: str):
    _safe_print(_c(Colors.MAGENTA, f"  [Agent] {msg}"))

def print_tool(tool_name: str, params: dict):
    _safe_print(_c(Colors.BLUE, f"  [*] Tool invoked: ") + _c(Colors.BOLD, tool_name) + _c(Colors.DIM, f" {params}"))

def print_security(msg: str):
    _safe_print(_c(Colors.YELLOW + Colors.BOLD, f"  [SECURITY] {msg}"))

def print_banner():
    banner = f"""
{Colors.CYAN}{Colors.BOLD}+----------------------------------------------------------+
|           Windows AI Agent - FinTech Edition              |
|              Powered by Ollama  -  ReAct Loop             |
+----------------------------------------------------------+{Colors.RESET}
"""
    _safe_print(banner)

def print_divider():
    _safe_print(f"{Colors.DIM}{'-' * 58}{Colors.RESET}")
