import urllib.request
import urllib.error
import json

def query_ollama(prompt: str, host: str = "http://localhost:11434", model: str = "llama3") -> str:
    """
    Sends a request to local Ollama API.
    Uses native urllib.request to avoid external library dependencies.
    """
    url = f"{host}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    req_data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=req_data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            res_data = response.read().decode("utf-8")
            res_json = json.loads(res_data)
            return res_json.get("response", "").strip()
            
    except urllib.error.URLError as e:
        raise ConnectionError(
            f"Could not connect to Ollama at {host}. "
            "Please verify that Ollama is installed, running, and the model is loaded."
        ) from e
    except Exception as e:
        raise RuntimeError(f"Ollama API request failed: {str(e)}")
