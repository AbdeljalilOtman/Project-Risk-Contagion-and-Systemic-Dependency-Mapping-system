# GraphRAG Finance System - Startup Scripts

Two startup scripts are provided to easily launch the entire system.

## Quick Start

### Option 1: PowerShell (Windows Recommended)
```powershell
# Make sure execution policy allows scripts
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Run the startup script
.\run_system.ps1
```

The script will:
1. Check all prerequisites (Python, Node.js, venv)
2. Start Ollama LLM server (if not running)
3. Start FastAPI Backend on http://127.0.0.1:8000
4. Start Vue.js Frontend on http://localhost:5173
5. Verify all services are running
6. Automatically open browser to http://localhost:5173

### Option 2: Python (Cross-Platform)
```bash
python run_system.py
```

The script will:
1. Check all prerequisites
2. Start Ollama LLM server
3. Start Backend API
4. Start Frontend development server
5. Verify system health
6. Print instructions and access points

## What Each Script Does

### `run_system.ps1` (PowerShell)
- **Platform**: Windows
- **Method**: Opens separate PowerShell windows for each service
- **Benefit**: Easy to see each service's output in separate windows
- **Services**: Run in background windows you can close individually

### `run_system.py` (Python)
- **Platform**: Windows, macOS, Linux
- **Method**: Launches all services as background processes
- **Benefit**: Single unified interface with color-coded output
- **Services**: Run together with integrated status checking

## Service Details

### Ollama (LLM Server)
- **Port**: 11434
- **Model**: Gemma4:latest
- **Purpose**: Provides LLM inference for graph synthesis
- **Auto-Start**: Yes, if not already running
- **Manual Start**: `ollama serve`

### Backend API (FastAPI)
- **Port**: 8000
- **URL**: http://127.0.0.1:8000
- **Docs**: http://127.0.0.1:8000/docs (Swagger UI)
- **Purpose**: REST API for graph queries and analysis
- **Health Check**: http://127.0.0.1:8000/api/health

### Frontend (Vue.js)
- **Port**: 5173
- **URL**: http://localhost:5173
- **Purpose**: Interactive UI for submitting queries and visualizing results
- **Dev Mode**: Hot-reload enabled for development

## Troubleshooting

### Issue: "ollama command not found"
**Solution**: Install Ollama from https://ollama.ai

### Issue: Port already in use
**Solution**: 
```powershell
# Kill process on port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Issue: Python not found
**Solution**: Create virtual environment first
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Issue: Node.js not found
**Solution**: Install Node.js from https://nodejs.org

### Issue: Frontend doesn't load
**Solution**: Check that npm dependencies are installed
```bash
cd frontend
npm install
```

## Testing the System

Once all services are running:

### Quick Health Check
```bash
# Check API health
curl http://127.0.0.1:8000/api/health

# In PowerShell:
Invoke-WebRequest http://127.0.0.1:8000/api/health
```

### Run Full Test Suite
```bash
python test_llm_end_to_end.py
```

This runs all 3 guaranteed queries and verifies:
- ✅ API responsiveness
- ✅ Graph data loading
- ✅ Ollama LLM integration
- ✅ Query processing
- ✅ LLM answer generation

## Manual Service Control

### Start Individual Services

**Ollama:**
```bash
ollama serve
```

**Backend:**
```powershell
.\.venv\Scripts\Activate.ps1
python start_api.py
```

**Frontend:**
```bash
cd frontend
npm run dev
```

### Stop Services
- Close the respective terminal/window
- Or use Ctrl+C in the window

## Environment Setup

If you encounter issues, ensure environment is set up:

```powershell
# Navigate to project root
cd c:\Users\Student\Documents\GENAI_Project

# Create/activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend
npm install
cd ..

# Now ready to run scripts
.\run_system.ps1
# OR
python run_system.py
```

## Performance Notes

- **Initial Startup**: 30-60 seconds (Ollama model loading)
- **Query Processing**: 15-22 seconds per query (LLM inference)
- **Memory Usage**: ~6-7 GB (Ollama model + API + data)
- **Typical Throughput**: 3-4 queries/minute

## Success Indicators

You'll know the system started successfully when you see:
- ✓ Ollama: Running message
- ✓ Backend API: Started successfully message
- ✓ Frontend: Should start shortly message
- Browser opens to http://localhost:5173

## Using the System

1. **Query Interface**: Type your question in the query box
2. **Example Query**: "If Semiconductors & Tech sector experiences supply chain disruptions, which institutions face exposure?"
3. **Results**: See risk rankings, contagion paths, and LLM analysis
4. **Graph View**: Switch to graph tab to see 116-node network visualization
5. **API Docs**: Visit http://127.0.0.1:8000/docs for API documentation

## Stopping Everything

### PowerShell Script
- Close each service window individually, or
- Ctrl+C in each window

### Python Script
- Press Ctrl+C in the main terminal
- Services will stop gracefully

## Need Help?

Check these resources:
1. Error messages in service windows
2. API documentation: http://127.0.0.1:8000/docs
3. Test suite output: `python test_llm_end_to_end.py`
4. Project README.md
5. System analysis document: `SYSTEM_ANALYSIS_AND_VERIFICATION.md`

---

**Recommended**: Use PowerShell script on Windows for best experience with separate service windows.
