# Lightweight GraphRAG for Financial Risk Contagion

This project implements a lightweight GraphRAG pipeline for identifying hidden systemic risk contagion in financial networks. Includes a professional Vue.js frontend with interactive graph visualization and Cytoscape.js network explorer.

**Designed for**: 8GB-16GB RAM systems, runs entirely locally without Docker or cloud dependencies.

## Key Features

### Backend (Python)
- ✅ SEC EDGAR ingestion (10-K Item 1A + 13-F holdings)
- ✅ Temporal Knowledge Graph (local file-backed store)
- ✅ Dual-level retrieval (keyword + centrality ranking)
- ✅ Risk contagion analysis (multi-hop pathfinding)
- ✅ Ollama LLM integration (gemma4 default)
- ✅ FastAPI REST server with CORS support

### Frontend (Vue.js 3)
- ✅ Professional, clean UI with Tailwind CSS
- ✅ Interactive Cytoscape.js graph visualization
- ✅ Real-time contagion analysis
- ✅ Query interface with example questions
- ✅ Results explorer (institutions, paths, evidence)
- ✅ System status & data management
- ✅ Responsive design (desktop/tablet)

## Architecture

```
GraphRAG Finance/
├── src/graphrag_finance/          # Python backend
│   ├── api/server.py             # FastAPI application
│   ├── analysis/                 # Contagion analysis engine
│   ├── graph/                    # Graph store (local JSON)
│   ├── pipeline/                 # SEC ingestion pipeline
│   ├── retrieval/                # Dual-level retrieval
│   └── utils/                    # Ollama LLM client
├── frontend/                      # Vue.js 3 application
│   ├── src/
│   │   ├── components/           # Vue components
│   │   ├── services/             # API client
│   │   └── App.vue               # Root component
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
├── tests/                         # Pytest test suite
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

## What is implemented

- SEC EDGAR ingestion for:
  - 13-F holdings (structured)
  - 10-K Item 1A risk factors (unstructured)
- Temporal Knowledge Graph construction in a local file-backed graph store (default)
- Graph schema with nodes and relations:
  - Nodes: Institution, Company, Sector, RiskFactor, TextChunk
  - Edges: INVESTED_IN, VULNERABLE_TO, MENTIONS, CORRELATED_WITH
- Lightweight dual-level retrieval:
  - Low-level: local 1-hop graph context + supporting chunks
  - High-level: bridge detection with betweenness centrality
- Risk contagion analysis for multi-hop dependency questions
- Relation filtering guardrails for logical poisoning defense
- Unit tests with real graph store fixtures
- REST API with FastAPI
- Professional Vue.js frontend with Cytoscape.js

## What is intentionally excluded

- Evaluation pipeline code (RAGAS and judge model integration) is not included, per project requirement.

## Quick Start (Complete Stack)

### Prerequisites
- Python 3.11+
- Node.js 16+
- Ollama with gemma4 model installed
- 2 terminal windows

### Setup Backend (Terminal 1)

```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
& .\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Install in editable mode
pip install -e .

# Copy and edit environment file
copy .env.example .env
# Edit .env and set SEC_USER_AGENT, OLLAMA_MODEL=gemma4

# Initialize database
python -m graphrag_finance.main init-schema

# Start FastAPI server
python -m uvicorn graphrag_finance.api.server:app --host 127.0.0.1 --port 8000 --reload
```

Expected output:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Setup Frontend (Terminal 2)

```powershell
cd frontend

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
# Or use startup script:
& .\start-dev.ps1
```

Expected output:
```
VITE v5.0.8 ready in 234 ms
➜  Local:   http://localhost:5173/
```

### Use the System

1. Open browser: **http://localhost:5173**
2. Click "Load Demo Data" (Status panel)
3. Enter a question (Query panel)
4. View results and explore graph

## CLI Commands (Backend)

Run these from terminal with virtual environment activated:

```bash
# Initialize schema
python -m graphrag_finance.main init-schema

# Health check
python -m graphrag_finance.main healthcheck

# Reset graph
python -m graphrag_finance.main reset-store

# List sectors
python -m graphrag_finance.main list-sectors

# Load demo data
python -m graphrag_finance.main ingest-demo --file data/demo_dataset.json

# Query (CLI)
python -m graphrag_finance.main ask --question "If the automotive..."

# SEC data ingestion
python -m graphrag_finance.main ingest-sec --company-ciks 0000320193 0000789019 --manager-ciks 0001067983 --limit10k 1 --limit13f 1
```

## REST API Endpoints

All endpoints require FastAPI backend running on `http://localhost:8000`:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/health` | GET | Check API status |
| `/api/sectors` | GET | List all sectors |
| `/api/query` | POST | Execute contagion query |
| `/api/graph` | GET | Get graph for visualization |
| `/api/stats` | GET | Graph statistics |
| `/api/ingest` | POST | Load demo/SEC data |
| `/api/graph/reset` | POST | Clear graph |
| `/api/graph/init-schema` | POST | Initialize schema |

## Frontend Features

### Query Panel
- Natural language question input
- Quick-select example questions
- Max hops slider (1-5)
- Real-time error handling

### Graph Visualizer
- **Node Types**:
  - 🟢 Sectors (green)
  - 🟠 Companies (orange)
  - 🔴 Institutions (red)
  - 🟣 Risk Factors (purple)
  - 🔵 Text Chunks (blue)
- **Interactions**:
  - Click node → highlight + neighbors
  - Click background → deselect
  - Drag to pan, scroll to zoom
- **Relations**: INVESTED_IN, VULNERABLE_TO, MENTIONS, CORRELATED_WITH

### Results Panel
- LLM-synthesized answers
- Top institutions ranked by risk
- Contagion paths (multi-hop chains)
- Supporting evidence from filings

### Status Panel
- API health indicator
- Graph statistics (nodes/edges by type)
- Load demo data
- Clear graph
- Success/error messages

## Testing

### Run Unit Tests

```powershell
& .\.venv\Scripts\Activate.ps1
python -m pytest tests/ -v
```

Expected: 10 passed, 4 skipped (live tests)

### Run with Real Graph Store

Tests use real LocalGraphStore fixtures, not mocks. See `tests/conftest.py` and `tests/fixtures.py`.

### Live SEC Tests (Optional)

```powershell
$env:RUN_LIVE_SEC_TESTS="1"
python -m pytest tests/integration/test_sec_live.py -v
```

## Configuration

Edit `.env` file:

```bash
# SEC API
SEC_USER_AGENT=Your Name your.email@example.com

# Graph Backend
GRAPH_BACKEND=local                              # or 'memgraph'
LOCAL_GRAPH_PATH=data/local_graph_store.json

# Local LLM (Ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gemma4                              # ← Changed to gemma4!
OLLAMA_TIMEOUT_SECONDS=45

# GraphRAG Tuning
MAX_HOPS=3
MAX_CONTEXT_TOKENS=4000
MIN_RELATION_CONFIDENCE=0.55
CHUNK_SIZE=700
```

## Troubleshooting

### Backend Won't Start
- Ensure Python 3.11+ installed: `python --version`
- Activate venv: `& .\.venv\Scripts\Activate.ps1`
- Check port 8000 not in use: `netstat -ano | findstr :8000`

### Frontend Won't Load
- Ensure Node.js 16+ installed: `node --version`
- Check backend running: `curl http://localhost:8000/api/health`
- Wait 10 seconds for Vite to compile, refresh browser

### Graph Not Showing
- Load demo data first (Status panel)
- Check stats show nodes > 0
- Clear browser cache: Ctrl+Shift+Delete

### Queries Fail
- Verify Ollama running with gemma4: `ollama list`
- Check question format with examples
- Try simpler question first

## Documentation

- [SETUP.md](frontend/SETUP.md) - Frontend setup guide
- [TESTING_GUIDE.md](docs/TESTING_GUIDE.md) - Testing procedures
- [IMPLEMENTATION_REASONING.md](docs/IMPLEMENTATION_REASONING.md) - Architecture decisions
- [EXAMPLE_TESTING_GUIDES.md](docs/EXAMPLE_TESTING_GUIDES.md) - Testing scenarios
- [ANALYSIS_AND_PLAN.md](ANALYSIS_AND_PLAN.md) - Project improvements plan

## Recent Changes (Phase 1-3)

### Phase 1: Testing Improvements
- ✅ Real LocalGraphStore fixtures in `tests/fixtures.py`
- ✅ Pytest conftest with reusable fixtures
- ✅ Updated Ollama default to `gemma4`
- ✅ Replaced all mock objects with real instances

### Phase 2: FastAPI Backend
- ✅ 8 REST endpoints with proper models
- ✅ CORS support for localhost frontend
- ✅ Response models using Pydantic
- ✅ Error handling and status codes
- ✅ Health check and statistics endpoints
- ✅ Tested with real data (3 inst, 33 relations)

### Phase 3: Vue.js Frontend
- ✅ Clean, professional UI with Tailwind CSS
- ✅ Cytoscape.js graph visualization
- ✅ QueryPanel with examples
- ✅ ResultsPanel with formatted output
- ✅ GraphVisualizer with interactive nodes
- ✅ StatusPanel with data management
- ✅ API service with all endpoints
- ✅ Startup scripts (.ps1 and .bat)
- ✅ Comprehensive setup documentation

## Performance

| Component | Time | Notes |
|-----------|------|-------|
| API health check | <10ms | Instant response |
| Demo data ingestion | ~50s | One-time operation |
| Contagion query | 5-10s | Depends on graph size |
| Graph visualization | <500ms | Up to 500 nodes |
| Frontend startup | <3s | After npm install |


```

Run an actual-data local query after ingestion:

```bash
python -m graphrag_finance.main ask --question "If the commercial real estate sector weakens, which institutions are most exposed through multi-hop dependencies?"
```

Notes:
- SEC requests require a valid user agent configured in `.env`.
- Parsing quality depends on filing format variations.
- No Docker is required for the default local backend.

## Live SEC dataset testing

The project includes opt-in tests that hit real SEC EDGAR endpoints.

PowerShell:

```powershell
$env:RUN_LIVE_SEC_TESTS="1"
pytest -q tests/integration/test_sec_live.py
```

Local end-to-end actual-data test (SEC + local graph backend):

```powershell
$env:RUN_LIVE_SEC_E2E="1"
pytest -q tests/integration/test_local_actual_e2e.py
```

These tests validate:
- Listing recent 10-K filings for Apple (CIK `0000320193`)
- Extracting Item 1A risk-factor text from a real 10-K
- Listing recent 13F-HR filings for Berkshire manager CIK `0001067983`

For local end-to-end actual-data validation, follow `docs/TESTING_GUIDE.md` section "Local Actual-Data End-to-End Test".

The tests are skipped by default unless `RUN_LIVE_SEC_TESTS=1` is set.

## Project structure

- `src/graphrag_finance/` core implementation
- `tests/` unit tests
- `docs/TESTING_GUIDE.md` detailed testing process
- `docs/IMPLEMENTATION_REASONING.md` architecture and design rationale
- `docs/EXAMPLE_TESTING_GUIDES.md` scenario-based testing guides

## Hardware-aware defaults

- Context capped to 4000 tokens
- Multi-hop traversal capped to 3 hops
- Lightweight extraction fallback if local LLM is unavailable

## Disclaimer

This is a research and educational prototype, not financial advice.
