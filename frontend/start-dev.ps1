#!/usr/bin/env pwsh

# GraphRAG Finance Frontend Startup Script (PowerShell)
# Prerequisites: Node.js and npm must be installed

Write-Host ""
Write-Host "====================================" -ForegroundColor Cyan
Write-Host "GraphRAG Finance Frontend Setup" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
Write-Host ""

# Check if node is installed
try {
    $nodeVersion = node --version
    Write-Host "Node version: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Node.js is not installed or not in PATH" -ForegroundColor Red
    Write-Host ""
    Write-Host "To install Node.js:" -ForegroundColor Yellow
    Write-Host "1. Visit https://nodejs.org/"
    Write-Host "2. Download LTS version"
    Write-Host "3. Run the installer and follow instructions"
    Write-Host "4. Restart terminal"
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""

# Check if dependencies are installed
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: npm install failed" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
    Write-Host "Done!" -ForegroundColor Green
    Write-Host ""
}

# Check if backend is running
Write-Host "Checking if FastAPI backend is running..." -ForegroundColor Cyan
$backendTest = Test-NetConnection -ComputerName localhost -Port 8000 -ErrorAction SilentlyContinue
if (-not $backendTest.TcpTestSucceeded) {
    Write-Host "WARNING: FastAPI backend doesn't appear to be running on localhost:8000" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "To start the backend in another terminal:" -ForegroundColor Yellow
    Write-Host "  cd .."
    Write-Host "  & .\.venv\Scripts\Activate.ps1"
    Write-Host "  python -m uvicorn graphrag_finance.api.server:app --host 127.0.0.1 --port 8000 --reload"
    Write-Host ""
} else {
    Write-Host "Backend is running ✓" -ForegroundColor Green
}

# Start dev server
Write-Host ""
Write-Host "Starting Vite development server..." -ForegroundColor Cyan
Write-Host ""
Write-Host "Frontend will open at: http://localhost:5173" -ForegroundColor Yellow
Write-Host ""

npm run dev
