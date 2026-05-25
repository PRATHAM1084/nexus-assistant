import asyncio
import json
import os
import uuid

# Active WebSocket connections
active_connections = set()

# Pending approvals mapping: token -> {"event": asyncio.Event, "approved": bool, "user_notes": str}
pending_approvals = {}

# Local memory state
memory_data = {"rules": [], "do_not_touch": [], "history_summary": ""}

def load_memory():
    """Loads memory profile from memory_profile.json."""
    global memory_data
    mem_path = os.path.join(os.path.dirname(__file__), "memory_profile.json")
    if os.path.exists(mem_path):
        try:
            with open(mem_path, "r", encoding="utf-8") as f:
                memory_data = json.load(f)
        except Exception as e:
            print(f"Error loading memory profile: {e}")
    else:
        memory_data = {"rules": [], "do_not_touch": [], "history_summary": ""}

def save_memory():
    """Saves memory profile to memory_profile.json."""
    global memory_data
    mem_path = os.path.join(os.path.dirname(__file__), "memory_profile.json")
    try:
        with open(mem_path, "w", encoding="utf-8") as f:
            json.dump(memory_data, f, indent=2)
    except Exception as e:
        print(f"Error saving memory profile: {e}")

async def broadcast_log(message: str, stream: str = "info"):
    """
    Broadcasts real-time logs to all connected WebSocket clients.
    stream: "info" (orchestrator thoughts), "stdout" (shell output), "stderr" (shell error), "agent" (agent status updates)
    """
    if not active_connections:
        return
        
    payload = json.dumps({
        "type": "log",
        "stream": stream,
        "message": message
    })
    
    # Broadcast to all websocket connections
    for connection in active_connections:
        try:
            await connection.send_text(payload)
        except Exception:
            pass

async def request_user_approval(action_type: str, details: str, justification: str) -> bool:
    """
    Sends a WebSocket event requesting approval for a critical action.
    Blocks asynchronously until the user responds via the UI dashboard.
    """
    token = str(uuid.uuid4())
    event = asyncio.Event()
    
    pending_approvals[token] = {
        "event": event,
        "approved": False,
        "user_notes": ""
    }
    
    # Notify frontend
    approval_payload = json.dumps({
        "type": "approval_request",
        "token": token,
        "action_type": action_type,
        "details": details,
        "justification": justification
    })
    
    # Log to screen
    await broadcast_log(f"🔔 ACTION REQUIRED: Approving modification ({action_type})", "info")
    
    for connection in active_connections:
        try:
            await connection.send_text(approval_payload)
        except Exception:
            pass
            
    # Wait for the event to be set (Frontend responds with /approve or /deny socket message)
    try:
        await event.wait()
        result = pending_approvals[token]["approved"]
        notes = pending_approvals[token]["user_notes"]
        
        if result:
            await broadcast_log(f"✅ User APPROVED action: {action_type}", "info")
        else:
            await broadcast_log(f"❌ User DENIED action: {action_type}. Reason/Notes: {notes}", "stderr")
            
        return result
    finally:
        # Clean up
        if token in pending_approvals:
            del pending_approvals[token]
