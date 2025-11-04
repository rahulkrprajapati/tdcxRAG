"""FastAPI application for RAG system."""

import logging
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, status
from fastapi.middleware.cors import CORSMiddleware

from rag_system.config.settings import settings
from rag_system.ingestion.document_parser import DoclingParser
from rag_system.ingestion.indexer import QdrantIndexer
from rag_system.query.query_engine import QueryEngine
from rag_system.api.models import (
    IngestFileRequest,
    IngestURLRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    CollectionStatusResponse,
    DeleteCollectionResponse,
    HealthResponse,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global instances
indexer: Optional[QdrantIndexer] = None
parser: Optional[DoclingParser] = None
query_engine: Optional[QueryEngine] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown."""
    global indexer, parser, query_engine
    
    # Startup
    logger.info("Starting up RAG system...")
    
    try:
        # Initialize parser
        parser = DoclingParser(docling_url=settings.docling_url)
        logger.info("Docling parser initialized")
        
        # Initialize indexer
        indexer = QdrantIndexer(
            qdrant_host=settings.qdrant_host,
            qdrant_port=settings.qdrant_port,
            collection_name=settings.qdrant_collection_name,
            embedding_model=settings.embedding_model,
            enable_hybrid=settings.enable_hybrid,
            fastembed_sparse_model=settings.fastembed_sparse_model,
            batch_size=settings.batch_size,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            use_markdown_splitter=settings.use_markdown_splitter,
        )
        logger.info("Qdrant indexer initialized")
        
        # Load existing index if collection exists
        if indexer.collection_exists():
            logger.info(f"Collection '{settings.qdrant_collection_name}' exists, loading index...")
            index = indexer.load_index()
            
            # Initialize query engine
            query_engine = QueryEngine(
                index=index,
                openai_api_key=settings.openai_api_key,
                openai_model=settings.openai_model,
                openai_temperature=settings.openai_temperature,
                similarity_top_k=settings.similarity_top_k,
                sparse_top_k=settings.sparse_top_k,
                alpha=settings.alpha,
                vector_store_query_mode="hybrid" if settings.enable_hybrid else "default",
                use_agentic=settings.use_agentic_retrieval,
            )
            logger.info("Query engine initialized")
        else:
            logger.info(f"Collection '{settings.qdrant_collection_name}' does not exist yet")
        
        logger.info("RAG system startup complete")
        
    except Exception as e:
        logger.error(f"Error during startup: {str(e)}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down RAG system...")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    
    app = FastAPI(
        title=settings.api_title,
        description=settings.api_description,
        version=settings.api_version,
        lifespan=lifespan,
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Health check endpoint
    @app.get("/health", response_model=HealthResponse)
    async def health_check():
        """Health check endpoint."""
        qdrant_connected = False
        docling_connected = False
        
        try:
            if indexer:
                qdrant_connected = indexer.client.get_collections() is not None
        except:
            pass
        
        try:
            if parser:
                import httpx
                async with httpx.AsyncClient(timeout=5) as client:
                    response = await client.get(f"{settings.docling_url}/health")
                    docling_connected = response.status_code == 200
        except:
            pass
        
        return HealthResponse(
            status="healthy" if (qdrant_connected and docling_connected) else "degraded",
            qdrant_connected=qdrant_connected,
            docling_connected=docling_connected,
        )
    
    # Ingestion endpoints
    @app.post("/api/ingest/file", response_model=IngestResponse)
    async def ingest_file(request: IngestFileRequest):
        """Ingest a file from local filesystem."""
        global query_engine
        
        if not parser or not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            logger.info(f"Ingesting file: {request.file_path}")
            
            # Parse document
            documents = await parser.parse_file(request.file_path)
            
            # Check if documents were extracted
            if len(documents) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No content extracted from file. Please check the file format."
                )
            
            # Index documents
            if indexer.get_index() is None:
                await indexer.acreate_index(documents, batch_size=settings.batch_size)
                
                # Initialize query engine after first ingestion
                query_engine = QueryEngine(
                    index=indexer.get_index(),
                    openai_api_key=settings.openai_api_key,
                    openai_model=settings.openai_model,
                    openai_temperature=settings.openai_temperature,
                    similarity_top_k=settings.similarity_top_k,
                    sparse_top_k=settings.sparse_top_k,
                    alpha=settings.alpha,
                    vector_store_query_mode="hybrid" if settings.enable_hybrid else "default",
                    use_agentic=settings.use_agentic_retrieval,
                )
            else:
                indexer.add_documents(documents, batch_size=settings.batch_size)
            
            return IngestResponse(
                success=True,
                message=f"Successfully ingested file: {request.file_path}",
                num_documents=len(documents)
            )
            
        except Exception as e:
            logger.error(f"Error ingesting file: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e)
            )
    
    @app.post("/api/ingest/url", response_model=IngestResponse)
    async def ingest_url(request: IngestURLRequest):
        """Ingest a document from URL."""
        global query_engine
        
        if not parser or not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            logger.info(f"Ingesting URL: {request.url}")
            
            # Parse document
            documents = await parser.parse_url(request.url)
            
            # Check if documents were extracted
            if len(documents) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No content extracted from URL. Please check the URL and file format."
                )
            
            # Index documents
            if indexer.get_index() is None:
                await indexer.acreate_index(documents, batch_size=settings.batch_size)
                
                # Initialize query engine after first ingestion
                query_engine = QueryEngine(
                    index=indexer.get_index(),
                    openai_api_key=settings.openai_api_key,
                    openai_model=settings.openai_model,
                    openai_temperature=settings.openai_temperature,
                    similarity_top_k=settings.similarity_top_k,
                    sparse_top_k=settings.sparse_top_k,
                    alpha=settings.alpha,
                    vector_store_query_mode="hybrid" if settings.enable_hybrid else "default",
                    use_agentic=settings.use_agentic_retrieval,
                )
            else:
                indexer.add_documents(documents, batch_size=settings.batch_size)
            
            return IngestResponse(
                success=True,
                message=f"Successfully ingested URL: {request.url}",
                num_documents=len(documents)
            )
            
        except Exception as e:
            logger.error(f"Error ingesting URL: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e)
            )
    
    @app.post("/api/ingest/upload", response_model=IngestResponse)
    async def ingest_upload(file: UploadFile = File(...)):
        """Ingest an uploaded file."""
        global query_engine
        
        if not parser or not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            logger.info(f"Ingesting uploaded file: {file.filename}")
            
            # Read file bytes
            file_bytes = await file.read()
            
            # Parse document
            documents = await parser.parse_bytes(
                file_bytes,
                file.filename,
                file.content_type
            )
            
            # Index documents
            if len(documents) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No content extracted from file. Please check the file format."
                )
            
            if indexer.get_index() is None:
                await indexer.acreate_index(documents, batch_size=settings.batch_size)
                
                # Initialize query engine after first ingestion
                query_engine = QueryEngine(
                    index=indexer.get_index(),
                    openai_api_key=settings.openai_api_key,
                    openai_model=settings.openai_model,
                    openai_temperature=settings.openai_temperature,
                    similarity_top_k=settings.similarity_top_k,
                    sparse_top_k=settings.sparse_top_k,
                    alpha=settings.alpha,
                    vector_store_query_mode="hybrid" if settings.enable_hybrid else "default",
                    use_agentic=settings.use_agentic_retrieval,
                )
            else:
                indexer.add_documents(documents, batch_size=settings.batch_size)
            
            return IngestResponse(
                success=True,
                message=f"Successfully ingested file: {file.filename}",
                num_documents=len(documents)
            )
            
        except Exception as e:
            logger.error(f"Error ingesting upload: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e)
            )
    
    # Query endpoint
    @app.post("/api/query", response_model=QueryResponse)
    async def query(request: QueryRequest):
        """Query the RAG system."""
        if not query_engine:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No documents have been ingested yet"
            )
        
        try:
            # Update parameters if provided
            if any([
                request.similarity_top_k,
                request.sparse_top_k,
                request.alpha,
                request.mode,
                request.use_agent is not None
            ]):
                query_engine.update_parameters(
                    similarity_top_k=request.similarity_top_k,
                    sparse_top_k=request.sparse_top_k,
                    alpha=request.alpha,
                    vector_store_query_mode=request.mode,
                    use_agentic=request.use_agent,
                )
            
            # Execute query (with optional agent override)
            result = await query_engine.aquery(
                request.query,
                use_agent=request.use_agent
            )
            
            return QueryResponse(**result)
            
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e)
            )
    
    # Collection management endpoints
    @app.get("/api/collection/status", response_model=CollectionStatusResponse)
    async def collection_status():
        """Check collection status."""
        if not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        exists = indexer.collection_exists()
        
        return CollectionStatusResponse(
            exists=exists,
            collection_name=settings.qdrant_collection_name
        )
    
    @app.delete("/api/collection", response_model=DeleteCollectionResponse)
    async def delete_collection():
        """Delete the collection."""
        global query_engine, indexer
        
        if not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            if indexer.collection_exists():
                indexer.delete_collection()
                
                # Reset indexer's internal state
                indexer.index = None
                
                # Reset query engine
                query_engine = None
                
                logger.info(f"Collection '{settings.qdrant_collection_name}' deleted and system reset")
                
                return DeleteCollectionResponse(
                    success=True,
                    message=f"Collection '{settings.qdrant_collection_name}' deleted successfully"
                )
            else:
                return DeleteCollectionResponse(
                    success=False,
                    message=f"Collection '{settings.qdrant_collection_name}' does not exist"
                )
                
        except Exception as e:
            logger.error(f"Error deleting collection: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e)
            )
    
    return app

