@echo off
REM GraphRAG Finance Frontend Startup Script
REM This script starts the development server
REM Prerequisites: Node.js and npm must be installed

echo.
echo ====================================
echo GraphRAG Finance Frontend Setup
echo ====================================
echo.

REM Check if node is installed
where node >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Node.js is not installed or not in PATH
    echo.
    echo To install Node.js:
    echo 1. Visit https://nodejs.org/
    echo 2. Download LTS version
    echo 3. Run the installer and follow instructions
    echo 4. Restart terminal/command prompt
    echo.
    pause
    exit /b 1
)

echo Node version:
node --version
echo.

REM Check if dependencies are installed
if not exist "node_modules" (
    echo Installing dependencies...
    call npm install
    if %ERRORLEVEL% NEQ 0 (
        echo ERROR: npm install failed
        pause
        exit /b 1
    )
    echo Done!
    echo.
)

REM Check if backend is running
echo Checking if FastAPI backend is running...
powershell -Command "(Test-Connection -ComputerName localhost -Port 8000 -InformationAction Ignore) -eq $true" >nul
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: FastAPI backend doesn't appear to be running on localhost:8000
    echo.
    echo To start the backend, open another terminal and run:
    echo   cd ..
    echo   .venv\Scripts\activate
    echo   python -m uvicorn graphrag_finance.api.server:app --host 127.0.0.1 --port 8000 --reload
    echo.
)

REM Start dev server
echo.
echo Starting Vite development server...
echo.
echo Frontend will open at: http://localhost:5173
echo.
call npm run dev
