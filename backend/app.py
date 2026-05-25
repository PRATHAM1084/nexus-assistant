import asyncio
import json
import urllib.request
import os
import sys
import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from contextlib import asynccontextmanager

import config
import state
from agents.orchestrator import Orchestrator
from agents.specialists import STATIC_AGENTS, DYNAMIC_AGENTS

# Helper to resolve bundled resource paths for PyInstaller
def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

# Background worker task handle
stats_task = None

async def system_stats_worker():
    """Background task to broadcast system performance metrics every 3 seconds."""
    while True:
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage('C:\\').percent
            
            # Prepare payload
            payload = json.dumps({
                "type": "system_stats",
                "cpu": cpu,
                "ram": ram,
                "disk": disk
            })
            
            # Broadcast to active sockets
            for connection in list(state.active_connections):
                try:
                    await connection.send_text(payload)
                except Exception:
                    pass
        except Exception as e:
            print(f"Error in resource stats worker: {e}")
            
        await asyncio.sleep(3)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start system resource monitor
    global stats_task
    stats_task = asyncio.create_task(system_stats_worker())
    yield
    # Shutdown: Cancel stats monitor
    if stats_task:
        stats_task.cancel()

app = FastAPI(title="NexusAgent Backend API", lifespan=lifespan)

# Enable CORS for frontend development server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local dashboard development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HTTP Request Models
class SettingsUpdate(BaseModel):
    provider: str
    model: str
    api_key: str = ""
    ollama_host: str = ""
    approval_mode: str = "standard"

class MemoryUpdate(BaseModel):
    rules: list[str]
    do_not_touch: list[str]

class PromptUpdate(BaseModel):
    agent_name: str
    system_prompt: str

# API Endpoints
@app.get("/api/settings")
def get_settings():
    return {
        "provider": config.DEFAULT_PROVIDER,
        "gemini_model": config.GEMINI_API_MODEL,
        "ollama_model": config.OLLAMA_MODEL,
        "ollama_host": config.OLLAMA_HOST,
        "approval_mode": config.APPROVAL_MODE,
        "has_api_key": bool(config.GEMINI_API_KEY)
    }

@app.post("/api/settings")
def update_settings(settings: SettingsUpdate):
    config.DEFAULT_PROVIDER = settings.provider
    config.APPROVAL_MODE = settings.approval_mode
    if settings.provider == "gemini_api":
        config.GEMINI_API_MODEL = settings.model
        if settings.api_key:
            config.GEMINI_API_KEY = settings.api_key
    elif settings.provider == "ollama":
        config.OLLAMA_MODEL = settings.model
        if settings.ollama_host:
            config.OLLAMA_HOST = settings.ollama_host
    return {"status": "success", "message": "Settings updated."}

@app.get("/api/memory")
def get_memory():
    state.load_memory()
    return state.memory_data

@app.post("/api/memory")
def update_memory(mem: MemoryUpdate):
    state.memory_data["rules"] = mem.rules
    state.memory_data["do_not_touch"] = mem.do_not_touch
    state.save_memory()
    return {"status": "success", "message": "Memory profile saved."}

@app.get("/api/agents")
def get_agents():
    agents_list = []
    
    # Static agents
    for name, agent in STATIC_AGENTS.items():
        agents_list.append({
            "name": name,
            "type": "static",
            "tools": agent.tools,
            "system_prompt": agent.system_prompt
        })
        
    # Dynamic agents
    for name, agent in DYNAMIC_AGENTS.items():
        agents_list.append({
            "name": name,
            "type": "dynamic",
            "tools": agent.tools,
            "system_prompt": agent.system_prompt
        })
        
    return {"agents": agents_list}

@app.get("/api/agents/prompts")
def get_agent_prompts():
    prompts = {}
    for name, agent in STATIC_AGENTS.items():
        prompts[name] = agent.system_prompt
    return prompts

@app.post("/api/agents/prompts")
def update_agent_prompt(update: PromptUpdate):
    name = update.agent_name
    if name in STATIC_AGENTS:
        STATIC_AGENTS[name].system_prompt = update.system_prompt
        return {"status": "success", "message": f"Prompt updated for static agent '{name}'."}
    elif name in DYNAMIC_AGENTS:
        DYNAMIC_AGENTS[name].system_prompt = update.system_prompt
        return {"status": "error", "message": f"Agent '{name}' not found."}
    return {"status": "error", "message": f"Agent '{name}' not found."}

@app.get("/api/ollama/models")
def get_ollama_models():
    """Queries local Ollama list-tags endpoint to return downloaded models."""
    url = f"{config.OLLAMA_HOST}/api/tags"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
            models = [m["name"] for m in data.get("models", [])]
            return {"status": "success", "models": models}
    except Exception:
        return {
            "status": "offline", 
            "models": ["llama3", "mistral", "phi3", "gemma", "codellama"],
            "message": "Local Ollama is offline or not installed."
        }

# WebSocket Communication Server
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    state.active_connections.add(websocket)
    orchestrator = Orchestrator()
    
    try:
        state.load_memory()
        
        await websocket.send_text(json.dumps({
            "type": "system",
            "message": "Connected to NexusAgent System Core."
        }))
        
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            msg_type = payload.get("type")
            
            if msg_type == "chat":
                user_msg = payload.get("message", "")
                provider = payload.get("provider", config.DEFAULT_PROVIDER)
                model = payload.get("model")
                api_key = payload.get("api_key", "")
                ollama_host = payload.get("ollama_host", "")
                
                async def run_orchestrator_task():
                    try:
                        response = await orchestrator.chat(
                            user_message=user_msg,
                            provider=provider,
                            model=model,
                            api_key=api_key,
                            ollama_host=ollama_host
                        )
                        await websocket.send_text(json.dumps({
                            "type": "chat_response",
                            "content": response
                        }))
                    except Exception as e:
                        await websocket.send_text(json.dumps({
                            "type": "chat_response",
                            "content": f"System error processing request: {str(e)}"
                        }))
                
                asyncio.create_task(run_orchestrator_task())
                
            elif msg_type == "approval_response":
                token = payload.get("token")
                approved = payload.get("approved", False)
                notes = payload.get("user_notes", "")
                
                if token in state.pending_approvals:
                    state.pending_approvals[token]["approved"] = approved
                    state.pending_approvals[token]["user_notes"] = notes
                    state.pending_approvals[token]["event"].set()
                    
    except WebSocketDisconnect:
        state.active_connections.remove(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        if websocket in state.active_connections:
            state.active_connections.remove(websocket)

# ----------------- Serve Frontend Static Assets -----------------
dist_path = get_resource_path("dist")
if os.path.exists(dist_path):
    print(f"Mounting static assets from: {dist_path}")
    # Mount build assets
    app.mount("/assets", StaticFiles(directory=os.path.join(dist_path, "assets")), name="assets")
    
    # Catch-all route to serve the Single Page Application index.html
    @app.get("/{rest_of_path:path}")
    async def serve_frontend(rest_of_path: str):
        # Let API endpoints fall through (FastAPI matches routes in order; this catch-all is declared last)
        if rest_of_path.startswith("api") or rest_of_path == "ws":
            return None
        return FileResponse(os.path.join(dist_path, "index.html"))
        
    @app.get("/")
    async def serve_root():
        return FileResponse(os.path.join(dist_path, "index.html"))

if __name__ == "__main__":
    import uvicorn
    state.load_memory()
    uvicorn.run(app, host=config.HOST, port=config.PORT)
