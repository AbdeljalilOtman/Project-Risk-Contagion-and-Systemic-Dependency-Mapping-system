# GraphRAG Finance System - Startup Script for Windows
# Run this script to start all services: Ollama, Backend API, and Frontend

Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host "GraphRAG Finance System - Windows Startup Script" -ForegroundColor Cyan
Write-Host "========================================================================" -ForegroundColor Cyan
Write-Host ""

# Configuration
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
$frontendPath = Join-Path $projectRoot "frontend"
$venvPath = Join-Path $projectRoot ".venv"
$venvActivate = Join-Path $venvPath "Scripts" "Activate.ps1"

# Function to check if port is accessible
function Test-Port {
    param([string]$url, [int]$timeout = 2)
    try {
        $response = Invoke-WebRequest -Uri $url -TimeoutSec $timeout -ErrorAction Stop
        return $response.StatusCode -eq 200
    }
    catch {
        return $false
    }
}

# Step 1: Check Prerequisites
Write-Host "[1/5] Checking Prerequisites..." -ForegroundColor Yellow
Write-Host ""

# Check Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  ✓ Python: $pythonVersion"
}
catch {
    Write-Host "  ✗ Python not found!" -ForegroundColor Red
}

# Check Node.js
try {
    $nodeVersion = node --version 2>&1
    Write-Host "  ✓ Node.js: $nodeVersion"
}
catch {
    Write-Host "  ⚠ Node.js not found (frontend may not run)"
}

# Check venv
if (Test-Path $venvPath) {
    Write-Host "  ✓ Virtual Environment found"
}
else {
    Write-Host "  ✗ Virtual Environment not found" -ForegroundColor Red
    exit 1
}

# Check Ollama
try {
    $ollamaCheck = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 1 -ErrorAction SilentlyContinue
    if ($ollamaCheck.StatusCode -eq 200) {
        Write-Host "  ✓ Ollama: Already running on localhost:11434"
        $ollamaRunning = $true
    }
}
catch {
    Write-Host "  ⚠ Ollama: Not running (will start separately)"
    $ollamaRunning = $false
}

Write-Host ""

# Step 2: Start Ollama
Write-Host "[2/5] Starting Ollama LLM Server..." -ForegroundColor Yellow

if ($ollamaRunning) {
    Write-Host "  ✓ Ollama already running on port 11434"
}
else {
    try {
        Write-Host "  → Starting Ollama in background..."
        Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden
        
        # Wait for Ollama to start
        $maxWait = 30
        $waited = 0
        while ($waited -lt $maxWait) {
            if (Test-Port "http://localhost:11434/api/tags" 1) {
                Write-Host "  ✓ Ollama started successfully"
                break
            }
            Start-Sleep -Seconds 1
            $waited++
        }
        
        if ($waited -eq $maxWait) {
            Write-Host "  ⚠ Ollama startup timed out - it may still be starting"
        }
    }
    catch {
        Write-Host "  ✗ Failed to start Ollama: $_" -ForegroundColor Red
    }
}

Write-Host ""

# Step 3: Start Backend API
Write-Host "[3/5] Starting Backend API Server..." -ForegroundColor Yellow
Write-Host "  → Starting FastAPI on http://127.0.0.1:8000"

try {
    $backendScript = @"
    `$ErrorActionPreference = 'SilentlyContinue'
    Set-Location '$projectRoot'
    & '$venvActivate'
    python start_api.py
"@
    $backendScript | Out-File -FilePath "$env:TEMP\start_backend.ps1" -Encoding UTF8
    Start-Process powershell -ArgumentList "-NoExit", "-File", "$env:TEMP\start_backend.ps1" -WindowStyle Normal
    
    Start-Sleep -Seconds 3
    
    if (Test-Port "http://127.0.0.1:8000/api/health" 2) {
        Write-Host "  ✓ Backend API started successfully"
    }
    else {
        Write-Host "  ⚠ Backend API may still be starting..."
    }
}
catch {
    Write-Host "  ✗ Failed to start backend: $_" -ForegroundColor Red
}

Write-Host ""

# Step 4: Start Frontend
Write-Host "[4/5] Starting Frontend Development Server..." -ForegroundColor Yellow

if (Test-Path $frontendPath) {
    Write-Host "  → Starting Vue.js dev server on http://localhost:5173"
    
    try {
        $frontendScript = @"
        `$ErrorActionPreference = 'SilentlyContinue'
        Set-Location '$frontendPath'
        npm run dev
"@
        $frontendScript | Out-File -FilePath "$env:TEMP\start_frontend.ps1" -Encoding UTF8
        Start-Process powershell -ArgumentList "-NoExit", "-File", "$env:TEMP\start_frontend.ps1" -WindowStyle Normal
        
        Write-Host "  ✓ Frontend should start shortly"
    }
    catch {
        Write-Host "  ✗ Failed to start frontend: $_" -ForegroundColor Red
    }
}
else {
    Write-Host "  ✗ Frontend directory not found" -ForegroundColor Red
}

Write-Host ""

# Step 5: Verify System
Write-Host "[5/5] Verifying System..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

$checks = @{
    "Ollama" = "http://localhost:11434/api/tags"
    "Backend API" = "http://127.0.0.1:8000/api/health"
    "Frontend" = "http://localhost:5173"
}

foreach ($check in $checks.GetEnumerator()) {
    if (Test-Port $check.Value 1) {
        Write-Host "  ✓ $($check.Name): Running"
    }
    else {
        Write-Host "  ⚠ $($check.Name): Not ready yet (may take a moment)"
    }
}

Write-Host ""

# Print Instructions
Write-Host "========================================================================" -ForegroundColor Green
Write-Host "SYSTEM STARTED SUCCESSFULLY" -ForegroundColor Green
Write-Host "========================================================================" -ForegroundColor Green
Write-Host ""

Write-Host "Access Points:" -ForegroundColor Cyan
Write-Host "  • Frontend:      http://localhost:5173"
Write-Host "  • Backend API:   http://127.0.0.1:8000"
Write-Host "  • API Docs:      http://127.0.0.1:8000/docs"
Write-Host "  • Ollama:        http://localhost:11434"
Write-Host ""

Write-Host "Quick Commands:" -ForegroundColor Cyan
Write-Host "  • Test Queries:  python test_llm_end_to_end.py"
Write-Host "  • Check Health:  Invoke-WebRequest http://127.0.0.1:8000/api/health"
Write-Host ""

Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "  1. Open http://localhost:5173 in your browser"
Write-Host "  2. Try a query: 'If Semiconductors & Tech sector experiences supply chain disruptions...'"
Write-Host "  3. Check the interactive graph visualization"
Write-Host "  4. Run full test suite: python test_llm_end_to_end.py"
Write-Host ""

Write-Host "Note: Services are running in separate windows. Close windows to stop them." -ForegroundColor Yellow
Write-Host ""

# Keep this window open
Write-Host "Press any key to open browser or wait..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Try to open browser
try {
    Start-Process "http://localhost:5173"
}
catch {
    Write-Host "Please open http://localhost:5173 in your browser manually"
}
