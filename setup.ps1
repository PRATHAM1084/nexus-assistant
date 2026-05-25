# NexusAgent Installer & Builder Script (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "        NEXUSAGENT AUTOMATED BUILDER         " -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan

# 1. Environment Validations
Write-Host "`n[1/5] Validating execution requirements..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version
    Write-Host "  Found Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Error "Python is not installed or not in system PATH. Install Python 3.10+ to continue."
}

try {
    $nodeVersion = node --version
    Write-Host "  Found Node: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Error "Node.js is not installed or not in system PATH. Install Node.js to continue."
}

# 2. Setup Backend Environment
Write-Host "`n[2/5] Setting up Python backend virtual environment..." -ForegroundColor Yellow
cd "$PSScriptRoot\backend"
if (-not (Test-Path ".venv")) {
    Write-Host "  Creating virtual environment (.venv)..."
    python -m venv .venv
}
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\pip" install fastapi uvicorn pydantic psutil pyautogui pillow pyinstaller


# 3. Setup and Compile Frontend Assets
Write-Host "`n[3/5] Compiling React frontend assets..." -ForegroundColor Yellow
cd "$PSScriptRoot\frontend"
Write-Host "  Installing node modules..."
npm install
Write-Host "  Building production HTML/CSS/JS bundles..."
npm run build

# 4. Synchronize Frontend Static Folder to Backend
Write-Host "`n[4/5] Syncing compiled assets to backend folder..." -ForegroundColor Yellow
$destDist = "$PSScriptRoot\backend\dist"
if (Test-Path $destDist) {
    Remove-Item -Recurse -Force $destDist
}
Copy-Item -Path "$PSScriptRoot\frontend\dist" -Destination $destDist -Recurse

# 5. Compile to Single Standalone Executable
Write-Host "`n[5/5] Packaging application with PyInstaller..." -ForegroundColor Yellow
cd "$PSScriptRoot\backend"

Write-Host "  Compiling NexusAgent.exe..."
& ".\.venv\Scripts\pyinstaller" --noconfirm --onefile --name="NexusAgent" --add-data "dist;dist" --add-data "memory_profile.json;." app.py

Write-Host "`n=============================================" -ForegroundColor Green
Write-Host "  NexusAgent successfully compiled!" -ForegroundColor Green
Write-Host "  Output binary path:" -ForegroundColor Green
Write-Host "  $PSScriptRoot\backend\dist\NexusAgent.exe" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Green
