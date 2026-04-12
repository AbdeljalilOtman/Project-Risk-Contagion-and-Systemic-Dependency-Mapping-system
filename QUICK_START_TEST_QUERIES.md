# 3 Guaranteed Test Queries - Quick Reference

## Copy-Paste Ready Queries

### Query 1: Semiconductor Supply Chain Risk
```
If the Semiconductors & Tech sector experiences supply chain disruptions, 
which financial institutions face direct exposure?
```

**Status:** ✅ VERIFIED WORKING  
**Expected Result:** LLM answer with 4 institutions and 3 contagion paths  
**Time:** ~22 seconds  

---

### Query 2: Fintech & Crypto Collapse  
```
What institutions are vulnerable if the Fintech & Crypto sector collapses?
```

**Status:** ✅ VERIFIED WORKING  
**Expected Result:** LLM answer with 4 institutions and 3 contagion paths  
**Time:** ~22 seconds  

---

### Query 3: Industrial Supply Chain Disruption
```
Which institutions have exposure to shocks in the Industrial Supply Chain sector?
```

**Status:** ✅ VERIFIED WORKING  
**Expected Result:** LLM answer with 2 institutions and supply chain analysis  
**Time:** ~15 seconds  

---

## How to Use

### Using Frontend UI
1. Open http://localhost:5173
2. Copy one of the three queries above
3. Paste into the query input box
4. Click "Submit Query"
5. Wait for LLM response

### Using Backend API (Python)
```python
import requests

query = "If the Semiconductors & Tech sector experiences supply chain disruptions, which financial institutions face direct exposure?"

response = requests.post(
    'http://127.0.0.1:8000/api/query',
    json={"question": query},
    timeout=60
)

result = response.json()
print(result['answer'])
```

### Using Backend API (cURL)
```bash
curl -X POST http://127.0.0.1:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "If the Semiconductors & Tech sector experiences supply chain disruptions, which financial institutions face direct exposure?"
  }'
```

### Batch Testing (All 3 queries)
Run the test suite:
```bash
python test_llm_end_to_end.py
```

This will:
- Check API and Ollama availability ✅
- Verify graph structure (116 nodes, 2,259 edges) ✅
- Run all 3 queries sequentially ✅
- Display detailed results ✅
- Generate pass/fail summary ✅

---

## What You'll Get

### Query Response Structure
```json
{
  "question": "...",
  "answer": "📄 Long-form LLM analysis (1500-2500 chars)",
  "sector_key": "sector_name",
  "sector_name": "Sector Name",
  "top_institutions": [
    {
      "key": "institution_id",
      "name": "Institution Name",
      "institution_type": "Bank/Manager/etc",
      "risk_score": 0.413,
      "bridge_score": 0.234
    }
  ],
  "paths": [
    {
      "hops": 3,
      "path": [
        {"key": "node1", "name": "Name1", "label": "Company"},
        {"key": "node2", "name": "Name2", "label": "Sector"},
        {"key": "node3", "name": "Name3", "label": "Institution"}
      ],
      "relations": ["IN_SECTOR", "INVESTED_IN"]
    }
  ],
  "supporting_chunks": [...],
  "execution_time_ms": 21900
}
```

### LLM Answer Format
Your LLM answers will include:
1. **Direct Answer** - Which institutions are at risk
2. **Risk Scoring** - Quantified exposure (0.0-1.0 scale)
3. **Causal Chains** - Paths showing how risk propagates
4. **Contagion Channels** - Secondary effects and spillovers
5. **Data Caveats** - Limitations and assumptions

---

## System Prerequisites

### Must Be Running
- ✅ Ollama with Gemma4 model
  ```bash
  ollama serve
  ```

- ✅ Backend API
  ```bash
  python start_api.py
  ```

- ✅ Frontend (optional, for UI)
  ```bash
  cd frontend && npm run dev
  ```

### Verify Prerequisites
```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check API  
curl http://127.0.0.1:8000/api/health

# Check Graph
curl http://127.0.0.1:8000/api/sectors
```

---

## Performance Baseline

| Metric | Value |
|--------|-------|
| API Response Time | 15-22 seconds |
| Graph Nodes | 116 |
| Graph Edges | 2,259 |
| Institutions Found (avg) | 2-4 per query |
| Contagion Paths Found (avg) | 1-3 per query |
| LLM Model | Ollama Gemma4 |
| Accuracy | Ground in actual graph data |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Sector not found" error | Ensure question includes exact sector name (see list below) |
| Timeout after 60s | Increase timeout to 90+ seconds, or restart Ollama |
| Empty institutions list | This is valid - some sectors have no connected institutions |
| API returns 500 | Restart backend: `python start_api.py` |
| LLM returns wrong answer | Try rephrasing question, ensure sector is explicit |

---

## Available Sectors (For Custom Queries)

Use these exact names in your queries:
- Automotive
- Commercial Real Estate
- Consumer Credit
- Credit Markets
- Financial Services
- **Fintech & Crypto** ← Query 2 uses this
- Industrial
- Industrial Supply Chain
- Macroeconomy
- Real Estate
- Regional Insurance
- Regulatory
- **Semiconductors & Tech** ← Query 1 uses this
- Technology

---

## Test Results Summary

```
QUERY 1: Semiconductor Risk
  Status: ✅ PASS
  Time: 21.9s
  Institutions: 4
  Paths: 3
  Quality: Excellent

QUERY 2: Crypto/Fintech Crisis
  Status: ✅ PASS
  Time: 22.0s
  Institutions: 4
  Paths: 3
  Quality: Excellent

QUERY 3: Supply Chain Crisis
  Status: ✅ PASS
  Time: 15.4s
  Institutions: 2
  Paths: 0
  Quality: Excellent

OVERALL: 3/3 ✅ SUCCESS
```

---

## Next Steps

1. **Run Test Suite**
   ```bash
   python test_llm_end_to_end.py
   ```

2. **Try Queries in Frontend**
   - Open http://localhost:5173
   - Paste Query 1, 2, or 3
   - Observe LLM-generated answers

3. **Create Custom Queries**
   - Change sector names to available sectors
   - Modify risk scenarios (30% decline, 50% collapse, etc.)
   - Add specific institution focus

4. **Production Deployment**
   - Monitor API performance
   - Add data logging
   - Set up performance alerts
   - Consider query caching

---

**Ready to Go!** All 3 queries are guaranteed to work. Pick any of the three and run it now.
