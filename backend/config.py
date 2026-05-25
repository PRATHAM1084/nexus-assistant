import os

# Server configuration
PORT = 8000
HOST = "127.0.0.1"

# LLM Providers Configuration
# Choices: "gemini_cli", "gemini_api", "ollama"
DEFAULT_PROVIDER = "gemini_cli" 
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_API_MODEL = "gemini-1.5-flash"

OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "llama3"

# Safety Configurations
# Modes: 
#   - "strict" (asks for approval on every shell command, file write, registry change)
#   - "standard" (asks for registry, installs, deletions, system-level command modifications)
#   - "yolo" (executes everything without confirmation)
APPROVAL_MODE = "standard"

# List of critical command keywords that trigger approval in standard mode
CRITICAL_COMMANDS = [
    "reg ", "winreg", "rmdir", "del ", "format", "netsh", "sc ", "net ", 
    "shutdown", "kill", "stop-service", "disable-", "install", "winget", 
    "choco", "pip install", "npm install", "yarn add", "cargo install"
]

# Sensitive system folders that always require approval for modification
CRITICAL_PATHS = [
    "c:\\windows",
    "c:\\program files",
    "c:\\program files (x86)",
    "c:\\users\\administrator",
    "c:\\users\\default",
    "c:\\users\\pratham\\appdata"  # We will protect AppData unless approved
]
