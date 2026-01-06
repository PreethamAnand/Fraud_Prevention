# 🛡️ Fraud Prevention System - Run Script

Write-Host "🛡️ Fraud Prevention System" -ForegroundColor Cyan
Write-Host "=========================" -ForegroundColor Cyan
Write-Host ""

$projectRoot = Get-Location

# Check if in correct directory
if (-not (Test-Path "backend")) {
    Write-Host "❌ Please run this script from the project root directory" -ForegroundColor Red
    exit 1
}

# Navigate to backend
Push-Location "backend"

# Check if venv exists, create if not
if (-not (Test-Path "venv")) {
    Write-Host "📦 Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate venv
Write-Host "🔧 Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Install requirements
Write-Host "📥 Installing dependencies..." -ForegroundColor Yellow
pip install -q -r requirements.txt

# Check .env
if (-not (Test-Path ".env")) {
    Write-Host "⚠️ .env not found, creating..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "⚠️ Please edit .env and add your OPENAI_API_KEY" -ForegroundColor Red
}

Write-Host ""
Write-Host "🚀 Starting Backend API..." -ForegroundColor Green
Write-Host "   http://localhost:8000" -ForegroundColor Cyan
Write-Host "   API Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""

# Start backend in new PowerShell window
$backendCommand = "cd '$projectRoot\backend'; .\venv\Scripts\Activate.ps1; python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000; Read-Host 'Press Enter to close'"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCommand

# Pop back to project root
Pop-Location

# Wait for backend to start
Write-Host "⏳ Waiting for backend to start (5 seconds)..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "🎨 Starting Streamlit UI..." -ForegroundColor Green
Write-Host "   http://localhost:8501" -ForegroundColor Cyan
Write-Host ""

# Start Streamlit
Set-Location "frontend"
streamlit run streamlit_app.py
