# 🛡️ Fraud Prevention System - Quick Setup & Run

Write-Host "🛡️ Fraud Prevention System - Quick Setup" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python
Write-Host "1️⃣ Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found. Please install Python 3.9+" -ForegroundColor Red
    exit 1
}

# Navigate to backend
Set-Location -Path "backend"

# Create virtual environment
Write-Host ""
Write-Host "2️⃣ Creating virtual environment..." -ForegroundColor Yellow
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "✅ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "✅ Virtual environment already exists" -ForegroundColor Green
}

# Activate virtual environment
Write-Host ""
Write-Host "3️⃣ Activating virtual environment..." -ForegroundColor Yellow
.\venv\Scripts\Activate.ps1
Write-Host "✅ Virtual environment activated" -ForegroundColor Green

# Install dependencies
Write-Host ""
Write-Host "4️⃣ Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt --quiet
Write-Host "✅ Dependencies installed" -ForegroundColor Green

# Check .env file
Write-Host ""
Write-Host "5️⃣ Checking environment configuration..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Write-Host "⚠️ .env file not found. Creating from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "⚠️ IMPORTANT: Edit .env and add your OPENAI_API_KEY!" -ForegroundColor Red
    Write-Host "   Get API key from: https://platform.openai.com/api-keys" -ForegroundColor White
} else {
    Write-Host "✅ .env file exists" -ForegroundColor Green
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "✅ Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "📝 Next Steps:" -ForegroundColor Yellow
Write-Host "   1. Edit backend/.env and add your OPENAI_API_KEY" -ForegroundColor White
Write-Host "   2. Run: .\run.ps1" -ForegroundColor White
Write-Host ""
Write-Host "🔑 Get OpenAI API Key:" -ForegroundColor Yellow
Write-Host "   https://platform.openai.com/api-keys" -ForegroundColor White
Write-Host ""
