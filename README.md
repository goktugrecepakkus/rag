# Windows AI Agent System - FinTech Edition

This project is part of the **IBS4346 FinTech course** by Dr. Ömür SALTIK. It builds an Intelligent Windows Automation Agent utilizing a local LLM (Ollama) and Python to seamlessly parse natural language requests and interact with Windows APIs autonomously via a ReAct loop.

## FinTech Scenario: Personal Finance Agent 💰
This agent includes a specialized **FinTech Use Case**: It acts as a Personal Finance Agent. By using the `analyze_transactions` tool, it can read a local CSV file (`transactions.csv`), aggregate spending by categories, compare it against a mock budget, and provide a clear summary of your financial status right in the chat.

## Security Features 🛡️
Security is a core FinTech competency. This agent implements a strict security layer:
- **Application Whitelist:** The agent can only launch pre-approved applications (`notepad`, `chrome`, `code`, `excel`, `python`, `calc`).
- **Forbidden Commands:** Execution of destructive terminal commands (e.g., `format`, `del`, `rd`, `shutdown`, `reg`) is strictly blocked.
- **User Confirmation:** Any risky operation (like modifying files, closing processes, or running terminal commands) triggers a **Confirmation Dialog**. The agent is paused until the user explicitly clicks "Yes" to authorize the action.
- **Audit Logging:** Every action, error, and ReAct cycle is logged with timestamps in `logs/agent.log`.
- **Fault Tolerance:** API calls have a retry loop built-in to handle timeouts or connection issues gracefully.

## Setup Requirements

- Windows 10 / 11
- Python 3.10+
- [Ollama](https://ollama.com) installed locally.

## Installation

1. Clone the repository.
2. Initialize and activate a Python virtual environment:
   ```cmd
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. Install the dependencies:
   ```cmd
   pip install -r requirements.txt
   ```
4. Pull the target model in Ollama:
   ```cmd
   ollama pull llama3.2
   ```

## Usage

### 1. Graphical User Interface (GUI) - Recommended
Run the Tkinter-based chat interface for a user-friendly experience with popup security dialogs:
```cmd
python gui.py
```

### 2. Command Line Interface (CLI)
You can also run the agent purely in the terminal:
```cmd
python ollama_agent.py
```

## AI Assistance Declaration
In accordance with academic integrity guidelines, parts of this code (such as UI boilerplate and tool abstractions) were developed with the assistance of an AI coding assistant (Google Gemini). All generated code was thoroughly reviewed, tested, and customized to fit the exact requirements and constraints of the assignment rubric.
