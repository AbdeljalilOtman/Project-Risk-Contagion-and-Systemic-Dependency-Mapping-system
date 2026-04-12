# GraphRAG Finance Frontend

Professional Vue.js 3 frontend for the GraphRAG Finance system with interactive graph visualization and real-time contagion analysis.

## Features

- **Query Interface** - Natural language question input with examples
- **Graph Visualization** - Interactive Cytoscape.js visualization of knowledge graph
- **Results Explorer** - View ranked institutions, contagion paths, and supporting evidence
- **System Status** - Monitor API health and graph statistics
- **Data Management** - Load demo data or clear graph
- **Responsive Design** - Works on desktop and tablet

## Architecture

```
frontend/
├── src/
│   ├── components/
│   │   ├── GraphVisualizer.vue    # Cytoscape.js graph visualization
│   │   ├── QueryPanel.vue         # Query input interface
│   │   ├── ResultsPanel.vue       # Results display
│   │   └── StatusPanel.vue        # System status and data management
│   ├── services/
│   │   └── api.js                 # FastAPI backend communication
│   ├── assets/
│   │   └── main.css               # Tailwind CSS styles
│   ├── App.vue                    # Root component
│   └── main.js                    # Entry point
├── index.html                     # HTML template
├── vite.config.js                 # Vite configuration
├── tailwind.config.js             # Tailwind CSS configuration
└── package.json                   # Dependencies
```

## Setup

### Prerequisites

- Node.js 16+ and npm

### Installation

```bash
cd frontend
npm install
```

### Development

Start the development server:

```bash
npm run dev
```

The frontend will be available at `http://localhost:5173`

**Important:** The FastAPI backend must be running on `http://localhost:8000` before starting the frontend.

### Build

Create a production build:

```bash
npm run build
```

Output will be in `dist/`

### Preview Production Build

```bash
npm run preview
```

## Components

### GraphVisualizer
Cytoscape.js-based interactive graph visualization showing:
- **Nodes**: Sectors (green), Companies (orange), Institutions (red), Risk Factors (purple)
- **Edges**: INVESTED_IN, VULNERABLE_TO, MENTIONS, CORRELATED_WITH relations
- **Interaction**: Click nodes to highlight neighbors, click background to deselect
- **Layout**: Force-directed layout (cose algorithm) with automatic fitting

### QueryPanel
Natural language query interface with:
- Textarea for question input
- Slider for controlling max path hops (1-5)
- Quick-select example questions
- Submit and clear buttons
- Error message display

### ResultsPanel
Displays contagion analysis results:
- **Answer**: LLM-generated synthesis
- **Top Institutions**: Ranked by risk score and bridge centrality
- **Contagion Paths**: Multi-hop dependency chains showing sector→institution flow
- **Supporting Chunks**: Evidence excerpts from SEC filings

### StatusPanel
System monitoring and data management:
- API health status indicator
- Graph statistics (node/edge counts by type)
- Load demo data button
- Clear graph button
- Success/error messages

## API Integration

The frontend communicates with the FastAPI backend via REST:

- `GET /api/health` - Check API status
- `GET /api/sectors` - List available sectors
- `POST /api/query` - Execute contagion query
- `GET /api/graph` - Get full graph for visualization
- `GET /api/stats` - Get graph statistics
- `POST /api/ingest` - Load demo data
- `POST /api/graph/reset` - Clear graph

## Styling

Uses **Tailwind CSS** for utility-first styling:
- Color scheme: Blue primary, green success, red danger, orange warning
- Responsive grid layout (1 col mobile, 4 col desktop)
- Custom components: buttons, cards, badges, input fields
- Clean, professional appearance

## Performance

- Graph visualization optimized for ~100 nodes, 100 edges
- Async query handling with loading overlay
- Efficient component re-rendering with Vue 3 composition API
- Debounced graph layout calculations

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Development Guidelines

1. Components use Vue 3 Composition API (`<script setup>` style)
2. Props and emits for component communication
3. Centralized API calls in `services/api.js`
4. Tailwind classes for styling (no scoped CSS where possible)
5. Reactive state with `ref()` and `reactive()`

## Troubleshooting

**Frontend won't load:**
- Ensure FastAPI backend is running on port 8000
- Check browser console for errors
- Verify CORS is enabled in FastAPI

**Graph not showing:**
- Check if data is ingested (use "Load Demo Data")
- Verify graph statistics show nodes > 0
- Check browser console for cytoscape errors

**Queries fail:**
- Ensure API is healthy (check status indicator)
- Try loading demo data first
- Check question format with examples

## Future Enhancements

- [ ] Advanced filtering by institution type, region
- [ ] Temporal slicing (view graph at different dates)
- [ ] Path cardinality metrics
- [ ] Export results to PDF
- [ ] User preferences/saved queries
- [ ] Dark mode
