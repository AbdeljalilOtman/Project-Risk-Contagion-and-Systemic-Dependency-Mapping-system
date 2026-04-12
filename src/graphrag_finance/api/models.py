"""
Data models for API requests and responses.
Uses Pydantic for validation and serialization.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    message: str = ""


class SectorInfo(BaseModel):
    """Sector information."""

    key: str
    name: str


class SectorListResponse(BaseModel):
    """List of sectors response."""

    sectors: list[SectorInfo]
    count: int


class QueryRequest(BaseModel):
    """Contagion query request."""

    question: str = Field(..., description="Natural language question about financial contagion", min_length=10)
    max_hops: int = Field(3, ge=1, le=5, description="Maximum path hops to explore")


class InstitutionResult(BaseModel):
    """Single institution result in contagion analysis."""

    key: str
    name: str
    institution_type: str
    risk_score: float
    bridge_score: float | None = None


class PathNode(BaseModel):
    """Single node in a contagion path."""

    key: str
    name: str
    label: str  # Sector, Company, Institution, RiskFactor, TextChunk


class ContagionPath(BaseModel):
    """Path showing dependency from sector to institution."""

    hops: int
    path: list[PathNode]
    relations: list[str]  # INVESTED_IN, VULNERABLE_TO, etc.


class SupportingChunk(BaseModel):
    """Evidence text chunk from filing."""

    key: str
    text: str
    source_doc: str
    filing_date: str


class QueryResponse(BaseModel):
    """Response to a contagion query."""

    question: str
    answer: str
    sector_key: str | None = None
    sector_name: str | None = None
    top_institutions: list[InstitutionResult]
    paths: list[ContagionPath]
    supporting_chunks: list[SupportingChunk]
    execution_time_ms: float


class GraphNode(BaseModel):
    """Node for graph visualization."""

    id: str  # key
    label: str  # Sector, Company, Institution, RiskFactor, TextChunk
    data: dict[str, Any]  # Contains name, institution_type, etc.


class GraphEdge(BaseModel):
    """Edge for graph visualization."""

    source: str  # src node key
    target: str  # dst node key
    relation: str  # INVESTED_IN, VULNERABLE_TO, etc.
    properties: dict[str, Any]  # Metadata


class GraphDataResponse(BaseModel):
    """Full graph data for Cytoscape visualization."""

    nodes: list[GraphNode]
    edges: list[GraphEdge]
    node_count: int
    edge_count: int


class IngestionRequest(BaseModel):
    """Request to ingest data."""

    type: str = Field("demo", description="Type: 'demo' or 'sec'")
    company_ciks: list[str] | None = None
    manager_ciks: list[str] | None = None
    limit_10k: int = 1
    limit_13f: int = 1


class IngestionResult(BaseModel):
    """Result of data ingestion."""

    type: str
    institutions_added: int
    companies_added: int
    sectors_added: int
    chunks_added: int
    relationships_added: int
    status: str  # "success" or "error"
    message: str
    execution_time_ms: float


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: str
    status_code: int
