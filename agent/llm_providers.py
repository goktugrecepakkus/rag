"""
LLM Provider Abstraction.
Currently handles local Ollama models.
Can be extended for nested local models or other local APIs in the future.
"""
import ollama
import logging
from config import OLLAMA_MODEL

def ask_ollama(messages: list[dict], model: str = None) -> str:
    """
    Send messages to local Ollama instance.
    If model is not specified, uses the default OLLAMA_MODEL from config.
    """
    target_model = model if model else OLLAMA_MODEL
    try:
        response = ollama.chat(model=target_model, messages=messages)
        return response['message']['content']
    except Exception as e:
        logging.error(f"Ollama Error with model {target_model}: {e}")
        return f"LLM'e ulaşılamadı ({target_model}): {e}"
