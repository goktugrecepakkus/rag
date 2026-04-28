# Windows AI Agent — FinTech Edition 🏦

An intelligent Windows automation agent built for a **FinTech** course at Dokuz Eylül University. It uses a local LLM ([Ollama](https://ollama.com)) with a **ReAct (Reasoning + Acting)** loop to interpret natural language commands, interact with the Windows OS, and perform FinTech security operations.

## Architecture

```mermaid
flowchart TD
    USER([👤 User]) -->|natural language| MAIN[main.py / Dashboard]
    MAIN --> CORE[agent/core.py<br/>ReAct Loop + Memory]
    CORE --> ORCH[agent/orchestrator.py<br/>Manager Agent]
    ORCH -->|Routes| AGENTS[System / File / GUI / FinTech / Excel]
    AGENTS --> LLM[🧠 Ollama LLM]
    AGENTS --> TOOLS[agent/tools.py<br/>Specific Toolsets]
    TOOLS --> GUI[GUI Automation<br/>Mouse/Keyboard]
    TOOLS --> MT5[MetaTrader 5<br/>Trading Macro]
    TOOLS --> FRAUD[agent/fraud.py<br/>Advanced Fraud Detection]
    TOOLS --> CRYPTO[agent/crypto_tools.py<br/>Crypto Portfolio]
```

## Features

### 🔧 Core (Week 1)
- Ollama LLM integration with configurable model
- Interactive terminal loop
- System information retrieval (CPU, RAM, Disk)

### ⚙️ Tools & Multi-Agent ReAct (Week 2 & 3 Upgrade)
- **Multi-Agent Orchestrator** — Manager Agent routes requests to specialized sub-agents (System, File, GUI, FinTech, Excel).
- **GUI Automation** — `pyautogui` based mouse clicking, keyboard typing, window management, and screenshots with Failsafe.
- **Conversation Memory** — Sliding window keeps context across multiple turns.

### 🔒 FinTech & Trading (Week 3)
- **MetaTrader 5 Demo Trading** — GUI macros to automate buying/selling in MT5.
- **Crypto Portfolio Monitor** — Fetches live prices using Binance public API.
- **RBAC & PIN Authentication** — Role-Based Access Control and SHA-256 hashed PIN for sensitive operations (Trading, Encryption).
- **Fraud Detection** — Advanced rule-based scoring engine for CSV/Excel data.
- **Audit Logging** — All GUI and sensitive actions logged.

### 🖥️ Dashboard (Bonus)
- **Streamlit Web UI** with 3 tabs:
  - 💬 Chat — Interactive agent conversation
  - 🔍 Fraud Analysis — CSV upload, visual charts, risk distribution
  - 📋 Audit Log — Review all logged actions

## Project Structure

```
windows-ai-agent/
├── agent/
│   ├── __init__.py
│   ├── core.py          # ReAct loop + conversation memory
│   ├── tools.py         # Tool definitions & dispatch
│   ├── security.py      # RBAC, PIN, audit, encryption
│   └── fraud.py         # Advanced fraud detection engine
├── dashboard/
│   └── app.py           # Streamlit web dashboard
├── data/
│   └── sample_transactions.csv  # 52-row sample dataset
├── tests/
│   ├── __init__.py
│   └── test_agent.py    # Unit & integration tests
├── config.py            # Centralized settings & color utilities
├── main.py              # CLI entry point (colored, argparse)
├── requirements.txt
├── start_agent.bat
├── .env.example
├── .gitignore
├── README.md
└── ANTIGRAVITY_CONTEXT.md
```

## Setup

### Prerequisites
- Windows 10 / 11
- Python 3.10+
- [Ollama](https://ollama.com) installed and running locally

### Installation

```bash
# Clone the repository
git clone https://github.com/goktugrecepakkus/rag.git
cd rag

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Pull the LLM model
ollama pull llama3.2

# Copy environment template
copy .env.example .env
# Edit .env with your ENCRYPTION_KEY (generate with Python):
# python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Usage

### Terminal Mode (CLI)
```bash
# Interactive (will prompt for role)
python main.py

# Direct with role
python main.py --role admin

# With specific model
python main.py --role analyst --model llama3.2:3b

# Help
python main.py --help
```

### Web Dashboard
```bash
streamlit run dashboard/app.py
```

### Run Tests
```bash
pytest tests/ -v
```

## Available Commands

| Command | Description |
|---|---|
| `exit` / `quit` | Exit the agent |
| `clear` | Clear conversation memory |
| `help` | Show available commands |

## Roles & Permissions

| Tool | Viewer | Analyst | Admin |
|---|:---:|:---:|:---:|
| get_system_info / processes | ✅ | ✅ | ✅ |
| open_application | ✅ | ✅ | ✅ |
| read_file / create_file | ✅ | ✅ | ✅ |
| excel_* tools | ✅ | ✅ | ✅ |
| crypto_tools | ✅ | ✅ | ✅ |
| analyze_transactions | ❌ | ✅🔑 | ✅🔑 |
| encrypt_report | ❌ | ✅🔑 | ✅🔑 |
| decrypt_report | ❌ | ❌ | ✅🔑 |
| run_command / close_app | ❌ | ❌ | ✅🔑 |
| GUI (mouse, keyboard) | ❌ | ❌ | ✅🔑 |
| execute_trade_gui | ❌ | ❌ | ✅🔑 |

🔑 = Requires PIN authentication

## Development Timeline

| Week | Focus | Status |
|---|---|---|
| Week 1 | Core infrastructure, Ollama integration | ✅ |
| Week 2 | ReAct loop, tool calling, file operations | ✅ |
| Week 3 | FinTech security suite, fraud detection, dashboard | ✅ |

## License
This project is developed as part of a FinTech course at Dokuz Eylül University.
