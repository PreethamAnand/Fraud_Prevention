@echo off
REM Fraud Prevention System - Run Script

echo.
echo ========================================
echo Fraud Prevention System
echo ========================================
echo.

REM Check if backend exists
if not exist "backend" (
    echo ERROR: backend folder not found. Run from project root.
    exit /b 1
)

cd backend

REM Check if venv exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo Virtual environment created
    echo.
)

REM Activate venv
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install requirements
echo Installing dependencies...
pip install -q -r requirements.txt

REM Check .env
if not exist ".env" (
    echo Creating .env file...
    copy .env.example .env
    echo .env created - please add your OPENAI_API_KEY
)

echo.
echo Starting Backend API...
echo http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Waiting 3 seconds for backend to start...
timeout /t 3

echo.
echo Starting Streamlit UI...
echo http://localhost:8501
echo.

cd ..\frontend
streamlit run streamlit_app.py

pause
