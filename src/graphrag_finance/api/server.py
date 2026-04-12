"""
FastAPI server for GraphRAG Finance.
Provides REST API endpoints for frontend communication.
"""

from __future__ import annotations

import json
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from graphrag_finance.analysis.risk_contagion import RiskContagionEngine
from graphrag_finance.config import get_settings
from graphrag_finance.graph.factory import create_graph_store
from graphrag_finance.pipeline.ingestion import IngestionPipeline
from graphrag_finance.api.models import (
    HealthResponse,
    SectorListResponse,
    SectorInfo,
    QueryRequest,
    QueryResponse,
    InstitutionResult,
    PathNode,
    ContagionPath,
    SupportingChunk,
    GraphDataResponse,
    GraphNode,
    GraphEdge,
    IngestionRequest,
    IngestionResult,
    ErrorResponse,
)


# Global instances (created on startup)
graph_store = None
engine = None
pipeline = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""
    global graph_store, engine, pipeline

    # Startup
    graph_store = create_graph_store()
    engine = RiskContagionEngine(graph_store)
    pipeline = IngestionPipeline(graph_store)

    yield

    # Shutdown
    if graph_store:
        graph_store.close()


app = FastAPI(
    title="GraphRAG Finance API",
    description="REST API for financial risk contagion analysis",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    try:
        is_healthy = graph_store.healthcheck() if graph_store else False
        status = "ok" if is_healthy else "degraded"
        message = "API and graph store operational" if is_healthy else "Graph store unavailable"
        return HealthResponse(status=status, message=message)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Health check failed: {str(e)}")


@app.get("/api/sectors", response_model=SectorListResponse)
async def get_sectors() -> SectorListResponse:
    """List all sectors in the graph."""
    try:
        if not graph_store:
            raise ValueError("Graph store not initialized")

        sectors_raw = graph_store.list_sectors()
        sectors = [SectorInfo(key=s["key"], name=s["name"]) for s in sectors_raw]
        sectors.sort(key=lambda x: x.name)

        return SectorListResponse(sectors=sectors, count=len(sectors))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve sectors: {str(e)}")


@app.post("/api/query", response_model=QueryResponse)
async def run_query(request: QueryRequest) -> QueryResponse:
    """Execute a contagion query."""
    try:
        if not engine or not graph_store:
            raise ValueError("Engine or graph store not initialized")

        start_time = time.time()

        # Run contagion analysis
        # Note: max_hops is used from config settings, not from request
        result = engine.analyze(question=request.question)

        execution_time = (time.time() - start_time) * 1000  # Convert to ms

        # Extract sector info from plan
        plan = engine.planner.plan(request.question)
        sector_key = None
        sector_name = None
        if plan.sector_name:
            sector_key = graph_store.resolve_sector_key(plan.sector_name)
            sector_name = plan.sector_name

        # Convert institutions to response model
        top_institutions = []
        for inst in result.top_institutions:
            top_institutions.append(
                InstitutionResult(
                    key=inst.get("institution_key", inst.get("key", "")),
                    name=inst.get("institution_name", inst.get("name", "")),
                    institution_type=inst.get("institution_type", "Unknown"),
                    risk_score=float(inst.get("risk_score", 0.0)),
                    bridge_score=float(inst.get("bridge_score")) if inst.get("bridge_score") else None,
                )
            )

        # Convert paths to response model
        paths = []
        for path_data in result.paths:
            path_nodes = []
            path_relations = path_data.get("path_rels", [])

            # Convert node names to PathNode objects
            for node_name in path_data.get("path_nodes", []):
                # Try to find the node in graph to get label
                found_node = None
                for node_key, node in graph_store.nodes.items():
                    if node.get("name") == node_name or node.get("key") == node_name:
                        found_node = node
                        break

                if found_node:
                    path_nodes.append(
                        PathNode(
                            key=found_node.get("key", node_name),
                            name=found_node.get("name", node_name),
                            label=found_node.get("label", "Unknown"),
                        )
                    )
                else:
                    # Fallback if node not found
                    path_nodes.append(
                        PathNode(key=node_name, name=node_name, label="Unknown")
                    )

            paths.append(
                ContagionPath(
                    hops=path_data.get("hops", 0),
                    path=path_nodes,
                    relations=path_relations,
                )
            )

        # Convert supporting chunks
        supporting_chunks = []
        for chunk in result.supporting_chunks:
            supporting_chunks.append(
                SupportingChunk(
                    key=chunk.get("key", ""),
                    text=chunk.get("text", ""),
                    source_doc=chunk.get("source_doc", ""),
                    filing_date=chunk.get("filing_date", ""),
                )
            )

        return QueryResponse(
            question=request.question,
            answer=result.answer,
            sector_key=sector_key,
            sector_name=sector_name,
            top_institutions=top_institutions,
            paths=paths,
            supporting_chunks=supporting_chunks,
            execution_time_ms=execution_time,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@app.get("/api/graph", response_model=GraphDataResponse)
async def get_graph_data() -> GraphDataResponse:
    """Get full graph data for visualization."""
    try:
        if not graph_store:
            raise ValueError("Graph store not initialized")

        # Convert nodes
        nodes = []
        for node_key, node_data in graph_store.nodes.items():
            node_model = GraphNode(
                id=node_key,
                label=node_data.get("label", "Unknown"),
                data={
                    "name": node_data.get("name", node_key),
                    "key": node_key,
                    **{k: v for k, v in node_data.items() if k not in ["key", "label", "name"]},
                },
            )
            nodes.append(node_model)

        # Convert edges
        edges = []
        for edge in graph_store.edges:
            edge_model = GraphEdge(
                source=edge["src"],
                target=edge["dst"],
                relation=edge["rel_type"],
                properties=edge.get("props", {}),
            )
            edges.append(edge_model)

        return GraphDataResponse(
            nodes=nodes,
            edges=edges,
            node_count=len(nodes),
            edge_count=len(edges),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve graph: {str(e)}")


@app.post("/api/ingest", response_model=IngestionResult)
async def ingest_data(request: IngestionRequest) -> IngestionResult:
    """Ingest demo or SEC data."""
    try:
        if not pipeline:
            raise ValueError("Pipeline not initialized")

        start_time = time.time()

        if request.type == "demo":
            result = pipeline.ingest_demo("data/demo_dataset.json")
        elif request.type == "sec":
            result = pipeline.ingest_sec(
                company_ciks=request.company_ciks or [],
                manager_ciks=request.manager_ciks or [],
                limit_10k=request.limit_10k,
                limit_13f=request.limit_13f,
            )
        else:
            raise ValueError(f"Unknown ingestion type: {request.type}")

        execution_time = (time.time() - start_time) * 1000

        return IngestionResult(
            type=request.type,
            institutions_added=result.get("institutions", 0),
            companies_added=result.get("companies", 0),
            sectors_added=result.get("sectors", 0),
            chunks_added=result.get("chunks", 0),
            relationships_added=result.get("relationships", 0),
            status="success",
            message=f"Successfully ingested {request.type} data",
            execution_time_ms=execution_time,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@app.post("/api/graph/reset")
async def reset_graph() -> dict:
    """Reset the graph (clear all data)."""
    try:
        if not graph_store:
            raise ValueError("Graph store not initialized")

        graph_store.reset_graph()
        return {"status": "success", "message": "Graph reset successfully"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reset graph: {str(e)}")


@app.post("/api/graph/init-schema")
async def init_schema() -> dict:
    """Initialize graph schema."""
    try:
        if not graph_store:
            raise ValueError("Graph store not initialized")

        graph_store.init_schema()
        return {"status": "success", "message": "Schema initialized"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to initialize schema: {str(e)}")


@app.get("/api/stats")
async def get_stats() -> dict:
    """Get graph statistics."""
    try:
        if not graph_store:
            raise ValueError("Graph store not initialized")

        # Count nodes by type
        node_counts = {}
        for node_data in graph_store.nodes.values():
            label = node_data.get("label", "Unknown")
            node_counts[label] = node_counts.get(label, 0) + 1

        # Count edges by type
        edge_counts = {}
        for edge in graph_store.edges:
            rel_type = edge.get("rel_type", "Unknown")
            edge_counts[rel_type] = edge_counts.get(rel_type, 0) + 1

        return {
            "node_counts": node_counts,
            "edge_counts": edge_counts,
            "total_nodes": len(graph_store.nodes),
            "total_edges": len(graph_store.edges),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "graphrag_finance.api.server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
