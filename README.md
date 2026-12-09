# Windows AI Finance Agent

A small Windows desktop assistant that uses a local language model to interact with selected applications and analyze personal finance data. The project was developed for the IBS4346 FinTech course taught by Dr. Ömür Saltık.

The goal was to explore how a local model can turn natural-language requests into tool calls while keeping the user involved in sensitive actions.

## Features

- Reads a sample transaction CSV and groups spending by category.
- Compares spending against a demonstration budget.
- Opens selected Windows applications and performs basic desktop tasks.
- Requests user approval for selected file and terminal operations.
- Records agent actions and errors in a local log.

The assistant uses a ReAct-style tool loop, Ollama and a Tkinter interface. It can also be run from the terminal.

## Setup

Requirements: Windows 10 or 11, Python 3.10 or later, and [Ollama](https://ollama.com/).

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
ollama pull llama3.2
```

Start the desktop interface:

```powershell
python gui.py
```

Or use the command-line version:

```powershell
python ollama_agent.py
```

Try asking the assistant to summarize spending in `transactions.csv`. The budget and transaction data are examples for demonstration.

## Files

| File | Purpose |
| --- | --- |
| `ollama_agent.py` | Model interaction, tools and approval logic |
| `gui.py` | Desktop chat interface |
| `transactions.csv` | Sample financial data |
| `.env.example` | Example environment configuration |

## Security and limitations

The agent includes application restrictions, command filtering, confirmation prompts for selected operations and audit logging. These are experimental controls, not a secure sandbox. The current shell execution and allowlist implementation need further hardening. Run the project in an isolated test environment and avoid using sensitive files.

## AI assistance

Google Gemini assisted with parts of the UI boilerplate and tool abstractions. The original project documentation records the review, testing and customization of that code for the course requirements.
