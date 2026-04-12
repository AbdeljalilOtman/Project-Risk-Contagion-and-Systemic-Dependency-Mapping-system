# Frontend Setup Guide

This guide explains how to set up and run the GraphRAG Finance frontend.

## Prerequisites

You need **Node.js 16+** and **npm** installed on your system.

### Check if Node.js is installed

Open PowerShell and run:

```powershell
node --version
npm --version
```

If you see version numbers, you're good. Otherwise, see "Install Node.js" below.

### Install Node.js

1. Visit https://nodejs.org/
2. Download the **LTS** (Long Term Support) version
3. Run the installer
4. Follow all prompts (accept defaults)
5. **Restart your terminal/PowerShell**
6. Verify installation with commands above

## Installation & Startup

### Option 1: Using PowerShell Script (Recommended)

```powershell
cd c:\Users\Student\Documents\GENAI_Project\frontend
& .\start-dev.ps1
```

This script will:
- Check if Node.js is installed ✓
- Install dependencies automatically ✓
- Warn if backend isn't running ⚠️
- Start the development server ✓

### Option 2: Using Batch Script

```cmd
cd c:\Users\Student\Documents\GENAI_Project\frontend
start-dev.bat
```

### Option 3: Manual Setup

```powershell
# 1. Install dependencies (one time)
cd c:\Users\Student\Documents\GENAI_Project\frontend
npm install

# 2. Start development server
npm run dev
```

## Running Frontend + Backend

You need **both** services running:

### Terminal 1 - Backend (FastAPI)

```powershell
cd c:\Users\Student\Documents\GENAI_Project
& .\.venv\Scripts\Activate.ps1
python -m uvicorn graphrag_finance.api.server:app --host 127.0.0.1 --port 8000 --reload
```

Expected output:
```
INFO:     Started server process [12345]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Terminal 2 - Frontend (Vue.js)

```powershell
cd c:\Users\Student\Documents\GENAI_Project\frontend
npm run dev
```

Expected output:
```
  VITE v5.0.8  ready in 234 ms
  ➜  Local:   http://localhost:5173/
```

### Open Browser

Visit: **http://localhost:5173**

You should see the GraphRAG Finance interface!

## Features to Test

### 1. Load Demo Data
- Click "Load Demo Data" button in Status panel
- Wait for success message
- Graph should populate with nodes and edges

### 2. Submit a Query
- Copy example: "If the automotive sector experiences a 20% downturn, which regional banks are most at risk?"
- Paste into Query textarea
- Click "Submit Query"
- Results should appear with:
  - Risk analysis answer
  - Top institutions ranked
  - Contagion paths
  - Supporting evidence

### 3. Explore Graph
- Hover over nodes in the graph
- Click a node to highlight it and neighbors
- Click background to deselect
- Different colors = different node types:
  - 🟢 Green = Sectors
  - 🟠 Orange = Companies
  - 🔴 Red = Institutions
  - 🟣 Purple = Risk Factors

## Troubleshooting

### "npm: command not found"
- **Cause**: Node.js not installed
- **Solution**: Install Node.js from https://nodejs.org/
- **Then**: Restart PowerShell/terminal

### "Cannot connect to localhost:8000"
- **Cause**: FastAPI backend not running
- **Solution**: Start backend in another terminal (see "Terminal 1" above)

### Graph doesn't show data
- **Cause**: Data not ingested yet
- **Solution**: Click "Load Demo Data" button in Status panel

### Page loads but is blank
- **Cause**: Build not complete
- **Solution**: Wait 10 seconds for Vite to finish, then refresh (F5)

### Styles look wrong
- **Cause**: CSS not compiled yet
- **Solution**: Close and restart `npm run dev`

### Port 5173 already in use
- **Cause**: Another process using the port
- **Solution**: 
  ```powershell
  # Kill existing process (if safe)
  Get-Process | Where-Object {$_.Port -eq 5173} | Stop-Process
  # Or just start with different port:
  npm run dev -- --port 5174
  ```

## Project Structure

```
frontend/
├── src/
│   ├── components/          # Vue components
│   │   ├── App.vue         # Root component
│   │   ├── GraphVisualizer.vue
│   │   ├── QueryPanel.vue
│   │   ├── ResultsPanel.vue
│   │   └── StatusPanel.vue
│   ├── services/           # API communication
│   │   └── api.js
│   ├── assets/             # Styles
│   │   └── main.css
│   └── main.js            # Entry point
├── index.html             # HTML template
├── package.json           # Dependencies
├── vite.config.js        # Build configuration
├── tailwind.config.js    # CSS framework
├── start-dev.ps1         # PowerShell startup
└── start-dev.bat         # Batch startup
```

## Development

### Add a New Component

1. Create `src/components/MyComponent.vue`
2. Add template, script, and styles
3. Import in `App.vue`
4. Use in template

### Modify Styles

Edit `src/assets/main.css` or update Tailwind classes in components.

### Add API Endpoint

1. Implement in backend `src/graphrag_finance/api/server.py`
2. Add to `frontend/src/services/api.js`
3. Call from component with `apiService.methodName()`

### Build for Production

```powershell
npm run build
# Output in: frontend/dist/
```

## Performance Tips

1. Load demo data before querying complex questions
2. Limit max_hops to 3-4 for faster results
3. Use specific sector keywords in questions
4. Graph visualization best with <500 nodes

## API Endpoints

All requests go to `http://localhost:8000/api`:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Check API status |
| `/sectors` | GET | List sectors |
| `/query` | POST | Execute contagion query |
| `/graph` | GET | Full graph for visualization |
| `/stats` | GET | Graph statistics |
| `/ingest` | POST | Load demo data |
| `/graph/reset` | POST | Clear graph |

## Need Help?

1. Check browser console (F12 → Console tab)
2. Check backend terminal for errors
3. Check frontend terminal for errors
4. Verify backend is running: http://localhost:8000/api/health
5. Try "Clear Graph" and "Load Demo Data" again

---

**Enjoy the GraphRAG Finance System!** 🚀
