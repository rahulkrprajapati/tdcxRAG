"""Pydantic models for API requests and responses."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# Ingestion models
class IngestFileRequest(BaseModel):
    """Request model for file ingestion."""
    file_path: str = Field(..., description="Path to the file to ingest")
    collection_name: Optional[str] = Field(None, description="Collection name (default: documents)")


class IngestURLRequest(BaseModel):
    """Request model for URL ingestion."""
    url: str = Field(..., description="URL of the document to ingest")
    collection_name: Optional[str] = Field(None, description="Collection name (default: documents)")


class IngestResponse(BaseModel):
    """Response model for ingestion."""
    success: bool = Field(..., description="Whether ingestion was successful")
    message: str = Field(..., description="Status message")
    num_documents: int = Field(..., description="Number of documents processed")


# Query models
class QueryRequest(BaseModel):
    """Request model for queries."""
    query: str = Field(..., description="Query text")
    collection_name: Optional[str] = Field(None, description="Collection name to query (default: documents)")
    similarity_top_k: Optional[int] = Field(None, description="Top K results to return")
    sparse_top_k: Optional[int] = Field(None, description="Sparse top K for hybrid search")
    alpha: Optional[float] = Field(None, description="Alpha for hybrid fusion")
    mode: Optional[str] = Field(None, description="Query mode: hybrid, default, or sparse")
    use_agent: Optional[bool] = Field(None, description="Use agentic retrieval (ReAct agent)")


class SourceNode(BaseModel):
    """Source node information."""
    text: str = Field(..., description="Text content of the source")
    score: float = Field(..., description="Relevance score")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Source metadata")


class QueryResponse(BaseModel):
    """Response model for queries."""
    response: str = Field(..., description="Generated response")
    sources: List[SourceNode] = Field(default_factory=list, description="Source nodes used")
    query: str = Field(..., description="Original query")
    mode: str = Field(..., description="Query mode used: 'agentic' or 'direct'")


# Collection management models
class CollectionStatusResponse(BaseModel):
    """Response model for collection status."""
    exists: bool = Field(..., description="Whether collection exists")
    collection_name: str = Field(..., description="Name of the collection")


class DeleteCollectionResponse(BaseModel):
    """Response model for collection deletion."""
    success: bool = Field(..., description="Whether deletion was successful")
    message: str = Field(..., description="Status message")


# Collections list model
class CollectionInfo(BaseModel):
    """Information about a collection."""
    name: str = Field(..., description="Collection name")
    vectors_count: Optional[int] = Field(None, description="Number of vectors in collection")
    points_count: Optional[int] = Field(None, description="Number of points in collection")


class ListCollectionsResponse(BaseModel):
    """Response model for listing collections."""
    collections: List[CollectionInfo] = Field(..., description="List of collections")
    total: int = Field(..., description="Total number of collections")


# Health check model
class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str = Field(..., description="Health status")
    qdrant_connected: bool = Field(..., description="Qdrant connection status")
    docling_connected: bool = Field(..., description="Docling connection status")

