# Windows AI Agent System

This project is part of the IBS4346 FinTech course. It builds an Intelligent Windows Automation Agent utilizing a local LLM (Ollama) and Python to seamlessly parse natural language requests and interact with Windows APIs.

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

For Week 1 functionality, run the agent script directly:
```cmd
python ollama_agent.py
```
This will initialize an interactive terminal loop to communicate with the local agent.
