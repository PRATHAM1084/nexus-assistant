import urllib.request
import urllib.parse
import re
import html
import state

async def ddg_search(query: str) -> dict:
    """
    Performs a web search via DuckDuckGo HTML endpoint and returns top results.
    Doesn't require API keys or external dependencies.
    """
    await state.broadcast_log(f"🌐 Searching the web for: '{query}'", "info")
    
    url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            html_content = response.read().decode("utf-8")
            
            # Simple regex parser to extract results from DDG HTML
            # Results are in class="result__body"
            results = []
            
            # Extract links and snippets
            body_matches = re.findall(r'<div class="result__body">.*?</div>\s*</div>', html_content, re.DOTALL)
            
            for match in body_matches[:5]:
                # Extract title and link
                title_link_match = re.search(r'<a class="result__url" href="(.*?)".*?>(.*?)</a>', match, re.DOTALL)
                snippet_match = re.search(r'<a class="result__snippet".*?>(.*?)</a>', match, re.DOTALL)
                
                if title_link_match:
                    href = title_link_match.group(1)
                    # Clean URL (DDG routes URLs through its own redirection)
                    unrouted = re.search(r'uddg=(.*?)(?:&|$)', href)
                    actual_url = urllib.parse.unquote(unrouted.group(1)) if unrouted else href
                    
                    title = re.sub(r'<[^>]*>', '', title_link_match.group(2)).strip()
                    title = html.unescape(title)
                    
                    snippet = ""
                    if snippet_match:
                        snippet = re.sub(r'<[^>]*>', '', snippet_match.group(1)).strip()
                        snippet = html.unescape(snippet)
                        
                    results.append({
                        "title": title,
                        "url": actual_url,
                        "snippet": snippet
                    })
            
            if not results:
                # Fallback simple search report
                return {"status": "success", "results": [], "message": "No results found. The query may be too specific or blocked."}
                
            return {"status": "success", "results": results}
            
    except Exception as e:
        error_msg = f"Search query failed: {str(e)}"
        await state.broadcast_log(error_msg, "stderr")
        return {"status": "error", "message": error_msg}

async def fetch_webpage(url: str) -> dict:
    """Fetches a webpage and returns a plain text summary of the body."""
    await state.broadcast_log(f"🌐 Fetching webpage: {url}", "info")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            html_content = response.read().decode("utf-8", errors="ignore")
            
            # Extract content in body
            body_match = re.search(r'<body.*?>(.*?)</body>', html_content, re.DOTALL | re.IGNORECASE)
            if not body_match:
                body_content = html_content
            else:
                body_content = body_match.group(1)
                
            # Strip scripts, styles, and html tags
            body_content = re.sub(r'<script.*?>.*?</script>', '', body_content, flags=re.DOTALL | re.IGNORECASE)
            body_content = re.sub(r'<style.*?>.*?</style>', '', body_content, flags=re.DOTALL | re.IGNORECASE)
            text_content = re.sub(r'<[^>]*>', ' ', body_content)
            
            # Clean up spacing
            text_content = html.unescape(text_content)
            lines = [line.strip() for line in text_content.splitlines()]
            text_clean = "\n".join([l for l in lines if l])
            text_clean = re.sub(r'\n+', '\n', text_clean)
            
            # Return first 3000 chars (model token friendly)
            return {"status": "success", "content": text_clean[:3000]}
            
    except Exception as e:
        error_msg = f"Failed to fetch url '{url}': {str(e)}"
        await state.broadcast_log(error_msg, "stderr")
        return {"status": "error", "message": error_msg}
