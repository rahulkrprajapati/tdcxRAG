"""FastAPI application for RAG system."""

import logging
from contextlib import asynccontextmanager
from typing import Optional, Dict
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
    ListCollectionsResponse,
    CollectionInfo,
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

# Cache for multiple collections
indexers_cache: Dict[str, QdrantIndexer] = {}
query_engines_cache: Dict[str, QueryEngine] = {}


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
    
    # Helper function to get or create indexer for collection
    def get_or_create_indexer(collection_name: str) -> QdrantIndexer:
        """Get or create indexer for a specific collection."""
        if collection_name not in indexers_cache:
            logger.info(f"Creating new indexer for collection: {collection_name}")
            indexers_cache[collection_name] = QdrantIndexer(
                qdrant_host=settings.qdrant_host,
                qdrant_port=settings.qdrant_port,
                collection_name=collection_name,
                embedding_model=settings.embedding_model,
                enable_hybrid=settings.enable_hybrid,
                fastembed_sparse_model=settings.fastembed_sparse_model,
                batch_size=settings.batch_size,
                chunk_size=settings.chunk_size,
                chunk_overlap=settings.chunk_overlap,
                use_markdown_splitter=settings.use_markdown_splitter,
            )
        return indexers_cache[collection_name]
    
    def get_or_create_query_engine(collection_name: str, indexer: QdrantIndexer) -> QueryEngine:
        """Get or create query engine for a specific collection."""
        if collection_name not in query_engines_cache:
            logger.info(f"Creating new query engine for collection: {collection_name}")
            if indexer.get_index() is None:
                raise ValueError(f"No index found for collection: {collection_name}")
            
            query_engines_cache[collection_name] = QueryEngine(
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
        return query_engines_cache[collection_name]
    
    # Ingestion endpoints
    @app.post("/api/ingest/file", response_model=IngestResponse)
    async def ingest_file(request: IngestFileRequest):
        """Ingest a file from local filesystem."""
        if not parser:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            collection_name = request.collection_name or settings.qdrant_collection_name
            logger.info(f"Ingesting file: {request.file_path} into collection: {collection_name}")
            
            # Get or create indexer for this collection
            col_indexer = get_or_create_indexer(collection_name)
            
            # Parse document
            documents = await parser.parse_file(request.file_path)
            
            # Check if documents were extracted
            if len(documents) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No content extracted from file. Please check the file format."
                )
            
            # Index documents
            if col_indexer.get_index() is None:
                await col_indexer.acreate_index(documents, batch_size=settings.batch_size)
                # Create query engine for this collection
                get_or_create_query_engine(collection_name, col_indexer)
            else:
                col_indexer.add_documents(documents, batch_size=settings.batch_size)
            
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
        if not parser:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            collection_name = request.collection_name or settings.qdrant_collection_name
            logger.info(f"Ingesting URL: {request.url} into collection: {collection_name}")
            
            # Get or create indexer for this collection
            col_indexer = get_or_create_indexer(collection_name)
            
            # Parse document
            documents = await parser.parse_url(request.url)
            
            # Check if documents were extracted
            if len(documents) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No content extracted from URL. Please check the URL and file format."
                )
            
            # Index documents
            if col_indexer.get_index() is None:
                await col_indexer.acreate_index(documents, batch_size=settings.batch_size)
                # Create query engine for this collection
                get_or_create_query_engine(collection_name, col_indexer)
            else:
                col_indexer.add_documents(documents, batch_size=settings.batch_size)
            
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
    async def ingest_upload(
        file: UploadFile = File(...),
        collection_name: Optional[str] = None
    ):
        """Ingest an uploaded file."""
        if not parser:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            coll_name = collection_name or settings.qdrant_collection_name
            logger.info(f"Ingesting uploaded file: {file.filename} into collection: {coll_name}")
            
            # Get or create indexer for this collection
            col_indexer = get_or_create_indexer(coll_name)
            
            # Read file bytes
            file_bytes = await file.read()
            
            # Parse document
            documents = await parser.parse_bytes(
                file_bytes,
                file.filename,
                file.content_type
            )
            
            # Check if documents were extracted
            if len(documents) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No content extracted from file. Please check the file format."
                )
            
            # Index documents
            if col_indexer.get_index() is None:
                await col_indexer.acreate_index(documents, batch_size=settings.batch_size)
                # Create query engine for this collection
                get_or_create_query_engine(coll_name, col_indexer)
            else:
                col_indexer.add_documents(documents, batch_size=settings.batch_size)
            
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
        collection_name = request.collection_name or settings.qdrant_collection_name
        
        # Get query engine for the requested collection
        if collection_name not in query_engines_cache:
            # Try to load the index if collection exists
            col_indexer = get_or_create_indexer(collection_name)
            if col_indexer.collection_exists():
                col_indexer.load_index()
                get_or_create_query_engine(collection_name, col_indexer)
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Collection '{collection_name}' does not exist or has no documents"
                )
        
        col_query_engine = query_engines_cache[collection_name]
        
        try:
            # Update parameters if provided
            if any([
                request.similarity_top_k,
                request.sparse_top_k,
                request.alpha,
                request.mode,
                request.use_agent is not None
            ]):
                col_query_engine.update_parameters(
                    similarity_top_k=request.similarity_top_k,
                    sparse_top_k=request.sparse_top_k,
                    alpha=request.alpha,
                    vector_store_query_mode=request.mode,
                    use_agentic=request.use_agent,
                )
            
            # Execute query (with optional agent override)
            result = await col_query_engine.aquery(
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
    @app.get("/api/collections", response_model=ListCollectionsResponse)
    async def list_collections():
        """List all available collections in Qdrant."""
        if not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            collections_info = indexer.client.get_collections().collections
            
            collections = []
            for coll in collections_info:
                coll_detail = indexer.client.get_collection(coll.name)
                collections.append(CollectionInfo(
                    name=coll.name,
                    vectors_count=coll_detail.vectors_count,
                    points_count=coll_detail.points_count,
                ))
            
            return ListCollectionsResponse(
                collections=collections,
                total=len(collections)
            )
        except Exception as e:
            logger.error(f"Error listing collections: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e)
            )
    
    @app.get("/api/collection/status", response_model=CollectionStatusResponse)
    async def collection_status(collection_name: Optional[str] = None):
        """Check collection status."""
        if not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        coll_name = collection_name or settings.qdrant_collection_name
        col_indexer = get_or_create_indexer(coll_name)
        exists = col_indexer.collection_exists()
        
        return CollectionStatusResponse(
            exists=exists,
            collection_name=coll_name
        )
    
    @app.delete("/api/collection", response_model=DeleteCollectionResponse)
    async def delete_collection(collection_name: Optional[str] = None):
        """Delete a collection."""
        if not indexer:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not initialized"
            )
        
        try:
            coll_name = collection_name or settings.qdrant_collection_name
            col_indexer = get_or_create_indexer(coll_name)
            
            if col_indexer.collection_exists():
                col_indexer.delete_collection()
                
                # Remove from caches
                if coll_name in indexers_cache:
                    del indexers_cache[coll_name]
                if coll_name in query_engines_cache:
                    del query_engines_cache[coll_name]
                
                logger.info(f"Collection '{coll_name}' deleted and removed from cache")
                
                return DeleteCollectionResponse(
                    success=True,
                    message=f"Collection '{coll_name}' deleted successfully"
                )
            else:
                return DeleteCollectionResponse(
                    success=False,
                    message=f"Collection '{coll_name}' does not exist"
                )
                
        except Exception as e:
            logger.error(f"Error deleting collection: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e)
            )
    
    return app

