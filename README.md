# Windows AI Agent — FinTech Edition

An autonomous Windows AI agent built for a FinTech course at Dokuz Eylul University. It uses a local LLM (Ollama) with a **ReAct (Reasoning + Acting)** loop to interpret natural language, execute tools, and perform FinTech operations — without asking the user to do anything manually.

## Architecture

```
User (natural language)
        │
        ▼
   main.py / dashboard/app.py
        │
        ▼
   agent/core.py  ←── ReAct Loop (Reason → Act → Observe → repeat)
        │                + Conversation Memory (sliding window)
        ▼
   agent/orchestrator.py  ←── Routes to specialized sub-agent
        │
   ┌────┴─────────────────────────────────────┐
   │    SYSTEM │ FILE │ GUI │ FINTECH │ EXCEL  │
   └────┬─────────────────────────────────────┘
        │
        ▼
   agent/tools.py  ←── Tool dispatch
   ├── agent/gui_tools.py       (mouse, keyboard, window, screenshot)
   ├── agent/trading_tools.py   (MT5 GUI automation)
   ├── agent/excel_tools.py     (19 Excel tools via openpyxl)
   ├── agent/crypto_tools.py    (live crypto prices via Binance)
   ├── agent/fraud.py           (rule-based fraud scoring engine)
   └── agent/security.py        (RBAC, PIN auth, AES encryption)
```

## What It Can Do

### System Agent
- Get CPU, RAM, disk info
- List running processes
- Open / close applications
- Run whitelisted shell commands

### File Agent
- Read, write, create text files

### GUI Agent
- Mouse: click, move, drag, scroll
- Keyboard: type, hotkeys, key presses
- Window: find, focus, restore minimized
- Screenshots, clipboard copy/paste
- Get screen size, mouse position

### FinTech Agent
- **MT5 Demo Trading** — fully autonomous:
  1. Checks if MetaTrader 5 window is open (`find_window`)
  2. Opens MT5 via Start Menu if needed
  3. Presses F9 to open New Order dialog
  4. Types the symbol (e.g. EURUSD), clears & sets volume
  5. Executes Buy (Alt+B) or Sell (Alt+S)
  6. Takes a screenshot as proof
- **Crypto Portfolio** — live prices from Binance public API
- **Fraud Detection** — rule-based scoring on CSV/Excel transaction data
- **Encrypt / Decrypt Reports** — AES-128 (Fernet) encryption
- **RBAC + PIN Auth** — role-based permissions with SHA-256 hashed PIN

### Excel Agent (19 tools)
| Tool | Description |
|---|---|
| excel_create_workbook | Create a new .xlsx file |
| excel_write_cell / write_range | Write single cell or bulk data |
| excel_read_cell / read_range | Read cell or range values |
| excel_add_sheet / list_sheets / delete_sheet | Sheet management |
| excel_format_cell | Bold, color, font size, alignment |
| excel_set_formula | Insert Excel formulas |
| excel_auto_width | Auto-fit column widths |
| excel_create_chart | Bar/line/pie charts |
| excel_add_table | Styled Excel table |
| excel_open_file | Open the file in Excel |
| get_excel_columns / excel_vlookup / excel_summary / excel_filter / excel_aggregate | Data analysis on CSV/Excel |

### Dashboard
Streamlit web UI with 3 tabs:
- **Chat** — interactive agent conversation
- **Fraud Analysis** — CSV upload, visual risk charts
- **Audit Log** — review all logged sensitive actions

## Project Structure

```
windows-ai-agent/
├── agent/
│   ├── core.py            # ReAct loop + conversation memory
│   ├── orchestrator.py    # Multi-agent router (5 specialized agents)
│   ├── tools.py           # Tool registry & dispatch
│   ├── gui_tools.py       # Mouse, keyboard, window, screenshot
│   ├── trading_tools.py   # MT5 GUI automation (execute_trade_gui)
│   ├── excel_tools.py     # 19 Excel/openpyxl tools
│   ├── crypto_tools.py    # Binance live crypto prices
│   ├── fraud.py           # Fraud scoring engine
│   ├── security.py        # RBAC, PIN, AES encryption, audit log
│   ├── llm_providers.py   # Ollama abstraction
│   └── __init__.py
├── dashboard/
│   └── app.py             # Streamlit web UI
├── data/
│   └── sample_transactions.csv   # 52-row demo dataset
├── tests/
│   └── test_agent.py
├── config.py              # All settings, colors, constants
├── main.py                # CLI entry point (argparse)
├── requirements.txt
├── start_agent.bat
├── .env.example
└── .gitignore
```

## Setup

### Prerequisites
- Windows 10 / 11
- Python 3.10+
- [Ollama](https://ollama.com) installed and running
- MetaTrader 5 (for trading features)

### Installation

```bash
git clone https://github.com/goktugrecepakkus/rag.git
cd rag

python -m venv venv
.\venv\Scripts\activate

pip install -r requirements.txt

# Pull the LLM model
ollama pull llama3.2

# Configure environment
copy .env.example .env
# Edit .env:
#   OLLAMA_MODEL=llama3.2:3b
#   ENCRYPTION_KEY=<generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())">
```

## Usage

### Terminal (CLI)
```bash
python main.py               # prompts for role
python main.py --role admin  # direct
python main.py --role admin --model llama3.2:3b
```

### Web Dashboard
```bash
streamlit run dashboard/app.py
```

### Run Tests
```bash
pytest tests/ -v
```

## Example Commands

```
EURUSD al 0.01 lot          → MT5'te EURUSD BUY işlemi açar (tam otomatik)
EURUSD sat                  → MT5'te EURUSD SELL açar
BTC fiyatı ne?              → Binance'tan canlı fiyat çeker
işlemleri analiz et         → sample_transactions.csv'yi fraud açısından tarar
raporu şifrele              → son raporu AES ile şifreler
sistem bilgisi              → CPU, RAM, disk durumu
rapor.xlsx oluştur          → Excel dosyası yarat, veri yaz, aç
```

## Roles & Permissions

| Tool | Viewer | Analyst | Admin |
|---|:---:|:---:|:---:|
| get_system_info, processes | ✅ | ✅ | ✅ |
| open_application | ✅ | ✅ | ✅ |
| read/write/create file | ✅ | ✅ | ✅ |
| excel_* tools | ✅ | ✅ | ✅ |
| crypto price tools | ✅ | ✅ | ✅ |
| analyze_transactions | ❌ | ✅ PIN | ✅ PIN |
| encrypt_report | ❌ | ✅ PIN | ✅ PIN |
| decrypt_report | ❌ | ❌ | ✅ PIN |
| run_command, close_app | ❌ | ❌ | ✅ PIN |
| GUI (mouse, keyboard) | ❌ | ❌ | ✅ PIN |
| execute_trade_gui | ❌ | ❌ | ✅ PIN |

PIN = Requires SHA-256 hashed PIN authentication

## How MT5 Trading Works

When you say "EURUSD al":
1. Agent detects FINTECH intent → routed to FINTECH sub-agent
2. `find_window("MetaTrader 5")` — checks if MT5 is running
3. If not running → `open_application("MetaTrader 5")` or Win key search fallback
4. `execute_trade_gui(symbol="EURUSD", action="buy", volume="0.01")`:
   - Focuses MT5 window (fails fast if not found)
   - F9 → New Order dialog
   - Ctrl+A → types symbol → Enter (confirms dropdown)
   - Tab → Ctrl+A → types volume
   - Alt+B (buy) or Alt+S (sell)
   - Takes screenshot as audit proof
5. Returns confirmation with screenshot path

## Development Timeline

| Week | Focus | Status |
|---|---|---|
| Week 1 | Ollama integration, CLI, system tools | Done |
| Week 2 | ReAct loop, tool calling, file & GUI tools | Done |
| Week 3 | FinTech suite: fraud, crypto, MT5, RBAC, dashboard | Done |
| Upgrade | Multi-agent orchestrator, Excel automation (19 tools) | Done |
| Fix | MT5 symbol input, fail-fast window detection, autonomous prompt | Done |

## License
Developed as part of a FinTech course at Dokuz Eylul University.
