"""
LLM Provider Abstraction.
Currently handles local Ollama models.
Can be extended for nested local models or other local APIs in the future.
"""
import ollama
import logging
import requests
from config import OLLAMA_MODEL, LLM_PROVIDER, DEEPSEEK_API_KEY

def ask_deepseek(messages: list[dict], model: str = "deepseek-chat") -> str:
    """Send messages to DeepSeek Cloud API."""
    if not DEEPSEEK_API_KEY:
        return "Error: DEEPSEEK_API_KEY is not set in environment."
        
    url = "https://api.deepseek.com/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
    }
    
    # Optional mapping if you want to use deepseek-reasoner
    api_model = "deepseek-reasoner" if "reasoner" in model.lower() else "deepseek-chat"
    
    data = {
        "model": api_model,
        "messages": messages,
        "temperature": 0.1
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        return response.json()['choices'][0]['message']['content']
    except Exception as e:
        logging.error(f"DeepSeek API Error: {e}")
        return f"LLM'e ulaşılamadı (DeepSeek): {e}"

def ask_ollama(messages: list[dict], model: str = None) -> str:
    """Send messages to local Ollama instance."""
    target_model = model if model else OLLAMA_MODEL
    try:
        response = ollama.chat(model=target_model, messages=messages)
        return response['message']['content']
    except Exception as e:
        logging.error(f"Ollama Error with model {target_model}: {e}")
        return f"LLM'e ulaşılamadı ({target_model}): {e}"

def ask_llm(messages: list[dict], model: str = None) -> str:
    """Unified endpoint to call the configured LLM provider."""
    if LLM_PROVIDER == "deepseek":
        return ask_deepseek(messages, model if model else "deepseek-chat")
    else:
        return ask_ollama(messages, model)

