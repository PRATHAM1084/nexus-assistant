import os
import glob
import config
import state

def is_critical_path(path: str) -> bool:
    """Checks if a path falls inside protected system folders."""
    abs_path = os.path.abspath(path).lower()
    for critical_p in config.CRITICAL_PATHS:
        if abs_path.startswith(critical_p.lower()):
            return True
    return False

async def read_local_file(filepath: str) -> dict:
    """Reads the contents of a local file."""
    try:
        if not os.path.exists(filepath):
            return {"status": "error", "message": f"File '{filepath}' does not exist."}
            
        await state.broadcast_log(f"📖 Reading file: {filepath}", "info")
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        return {"status": "success", "content": content}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def write_local_file(filepath: str, content: str, justification: str = "Create/Edit file") -> dict:
    """Writes content to a file. Prompts for approval if writing to a critical path."""
    if is_critical_path(filepath) or config.APPROVAL_MODE == "strict":
        approved = await state.request_user_approval(
            action_type="file_write",
            details=f"Path: {filepath}\nLength: {len(content)} characters",
            justification=justification
        )
        if not approved:
            return {"status": "denied", "message": "File write denied by user."}

    try:
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        await state.broadcast_log(f"✍️ Writing file: {filepath}", "info")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return {"status": "success", "message": f"File written successfully to '{filepath}'."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def search_files(directory: str, pattern: str) -> dict:
    """Searches for files matching a glob pattern."""
    try:
        await state.broadcast_log(f"🔍 Searching files: '{pattern}' in '{directory}'", "info")
        search_path = os.path.join(directory, "**", pattern)
        files = glob.glob(search_path, recursive=True)
        return {"status": "success", "files": [os.path.abspath(f) for f in files[:100]]}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def list_local_dir(directory: str) -> dict:
    """Lists files and folders inside a directory."""
    try:
        if not os.path.exists(directory):
            return {"status": "error", "message": f"Directory '{directory}' does not exist."}
            
        await state.broadcast_log(f"📁 Listing directory: {directory}", "info")
        items = os.listdir(directory)
        results = []
        for item in items:
            full_path = os.path.join(directory, item)
            results.append({
                "name": item,
                "path": os.path.abspath(full_path),
                "is_dir": os.path.isdir(full_path),
                "size": os.path.getsize(full_path) if os.path.isfile(full_path) else 0
            })
        return {"status": "success", "items": results}
    except Exception as e:
        return {"status": "error", "message": str(e)}
