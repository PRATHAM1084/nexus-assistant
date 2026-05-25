import urllib.request
import urllib.error
import json

def query_gemini_api(prompt: str, api_key: str, model: str = "gemini-1.5-flash") -> str:
    """
    Sends a request directly to the Google Gemini developer API.
    Uses native urllib.request for maximum compatibility without SDK installations.
    """
    if not api_key:
        raise ValueError("Gemini API key is required but missing. Provide it in Settings.")
        
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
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
            
            # Extract content from response structure
            candidates = res_json.get("candidates", [])
            if not candidates:
                raise RuntimeError("Empty response received from Gemini API.")
                
            parts = candidates[0].get("content", {}).get("parts", [])
            if not parts:
                raise RuntimeError("No text parts returned from Gemini API.")
                
            return parts[0].get("text", "").strip()
            
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        try:
            err_json = json.loads(err_body)
            err_msg = err_json.get("error", {}).get("message", err_body)
        except Exception:
            err_msg = err_body
        raise RuntimeError(f"Gemini API returned error HTTP {e.code}: {err_msg}")
    except urllib.error.URLError as e:
        raise ConnectionError(f"Network error connecting to Gemini API: {str(e.reason)}")
    except Exception as e:
        raise RuntimeError(f"Gemini API request failed: {str(e)}")
