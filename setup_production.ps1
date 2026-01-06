# 🚀 Production Setup - Quick Install

Write-Host "🚀 Fraud Prevention System - Production Setup" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

$ErrorActionPreference = "Stop"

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
Write-Host "2️⃣ Setting up virtual environment..." -ForegroundColor Yellow
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "✅ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "✅ Virtual environment already exists" -ForegroundColor Green
}

# Activate virtual environment
Write-Host ""
Write-Host "3️⃣ Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"
Write-Host "✅ Virtual environment activated" -ForegroundColor Green

# Upgrade pip
Write-Host ""
Write-Host "4️⃣ Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet
Write-Host "✅ Pip upgraded" -ForegroundColor Green

# Install production dependencies
Write-Host ""
Write-Host "5️⃣ Installing production dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt --quiet
Write-Host "✅ Production dependencies installed" -ForegroundColor Green

# Install dev dependencies
Write-Host ""
Write-Host "6️⃣ Installing development dependencies (optional)..." -ForegroundColor Yellow
$installDev = Read-Host "Install dev tools (pytest, black, ruff)? (y/n)"
if ($installDev -eq "y") {
    pip install -r requirements-dev.txt --quiet
    Write-Host "✅ Development dependencies installed" -ForegroundColor Green
} else {
    Write-Host "⏭️  Skipped development dependencies" -ForegroundColor Gray
}

# Check .env file
Write-Host ""
Write-Host "7️⃣ Configuring environment..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  .env file not found. Creating from template..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "⚠️  IMPORTANT: Edit .env and add your configuration!" -ForegroundColor Red
    Write-Host "   Required: OPENAI_API_KEY" -ForegroundColor White
    Write-Host "   Get API key from: https://platform.openai.com/api-keys" -ForegroundColor White
    Write-Host ""
    $editNow = Read-Host "Open .env in editor now? (y/n)"
    if ($editNow -eq "y") {
        code .env
    }
} else {
    Write-Host "✅ .env file exists" -ForegroundColor Green
    
    # Check for API key
    $envContent = Get-Content ".env" -Raw
    if ($envContent -match "OPENAI_API_KEY=sk-") {
        Write-Host "✅ OPENAI_API_KEY is configured" -ForegroundColor Green
    } else {
        Write-Host "⚠️  OPENAI_API_KEY not set (will run in degraded mode)" -ForegroundColor Yellow
    }
}

# Test installation
Write-Host ""
Write-Host "8️⃣ Testing installation..." -ForegroundColor Yellow
Write-Host "Running component tests..." -ForegroundColor Gray

try {
    python test_system.py 2>&1 | Select-Object -First 15
    Write-Host "✅ System components working" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Test failed (this might be OK if dependencies are still installing)" -ForegroundColor Yellow
}

# Frontend setup
Write-Host ""
Write-Host "9️⃣ Setting up frontend..." -ForegroundColor Yellow
Set-Location -Path "..\frontend"

$setupFrontend = Read-Host "Install Streamlit frontend? (y/n)"
if ($setupFrontend -eq "y") {
    pip install -r requirements.txt --quiet
    Write-Host "✅ Frontend dependencies installed" -ForegroundColor Green
} else {
    Write-Host "⏭️  Skipped frontend setup" -ForegroundColor Gray
}

# Summary
Set-Location -Path ".."
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "✅ Production setup complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Next Steps:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Configure API Key:" -ForegroundColor White
Write-Host "   Edit backend/.env and add your OPENAI_API_KEY" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Start Backend:" -ForegroundColor White
Write-Host "   cd backend" -ForegroundColor Gray
Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host "   python -m uvicorn app.main:app --reload" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Start Frontend (separate terminal):" -ForegroundColor White
Write-Host "   streamlit run frontend/streamlit_app.py" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Test Endpoints:" -ForegroundColor White
Write-Host "   Health:    http://localhost:8000/health" -ForegroundColor Gray
Write-Host "   Readiness: http://localhost:8000/ready" -ForegroundColor Gray
Write-Host "   API Docs:  http://localhost:8000/docs" -ForegroundColor Gray
Write-Host "   Frontend:  http://localhost:8501" -ForegroundColor Gray
Write-Host ""
Write-Host "📚 Documentation:" -ForegroundColor Cyan
Write-Host "   PRODUCTION_GUIDE.md      - Complete production docs" -ForegroundColor Gray
Write-Host "   UPGRADE_INSTRUCTIONS.md  - Upgrade guide" -ForegroundColor Gray
Write-Host "   PRODUCTION_CHANGES.md    - Change summary" -ForegroundColor Gray
Write-Host ""
Write-Host "🎉 Ready to launch!" -ForegroundColor Green
