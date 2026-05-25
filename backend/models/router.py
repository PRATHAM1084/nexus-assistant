from models.gemini_cli import query_gemini_cli
from models.gemini_api import query_gemini_api
from models.ollama import query_ollama
import config

def generate_response(prompt: str, provider: str = None, model: str = None, api_key: str = "", ollama_host: str = "") -> str:
    """
    Routes prompt to selected model provider.
    """
    if not provider:
        provider = config.DEFAULT_PROVIDER
        
    provider = provider.lower()
    
    if provider == "gemini_cli":
        return query_gemini_cli(prompt, model=model)
    elif provider == "gemini_api":
        active_api_key = api_key or config.GEMINI_API_KEY
        active_model = model or config.GEMINI_API_MODEL
        return query_gemini_api(prompt, active_api_key, model=active_model)
    elif provider == "ollama":
        active_host = ollama_host or config.OLLAMA_HOST
        active_model = model or config.OLLAMA_MODEL
        return query_ollama(prompt, active_host, model=active_model)
    else:
        raise ValueError(f"Unknown model provider: {provider}. Choose 'gemini_cli', 'gemini_api', or 'ollama'.")
