"""Indexer for storing documents in Qdrant with hybrid search."""

import logging
from typing import List, Optional
from llama_index.core import VectorStoreIndex, StorageContext, Settings
from llama_index.core.schema import Document
from llama_index.vector_stores.qdrant import QdrantVectorStore
from llama_index.embeddings.fastembed import FastEmbedEmbedding
from qdrant_client import QdrantClient, AsyncQdrantClient

logger = logging.getLogger(__name__)


class QdrantIndexer:
    """Indexer for Qdrant with hybrid search support."""
    
    def __init__(
        self,
        qdrant_host: str,
        qdrant_port: int,
        collection_name: str,
        embedding_model: str = "BAAI/bge-base-en-v1.5",
        enable_hybrid: bool = True,
        fastembed_sparse_model: str = "Qdrant/bm25",
        batch_size: int = 20,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ):
        """
        Initialize Qdrant indexer.
        
        Args:
            qdrant_host: Qdrant host
            qdrant_port: Qdrant port
            collection_name: Name of the collection
            embedding_model: BGE embedding model name
            enable_hybrid: Enable hybrid search
            fastembed_sparse_model: Sparse embedding model for hybrid search
            batch_size: Batch size for embedding generation
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
        """
        self.collection_name = collection_name
        self.enable_hybrid = enable_hybrid
        
        # Initialize Qdrant clients
        self.client = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.aclient = AsyncQdrantClient(host=qdrant_host, port=qdrant_port)
        
        # Initialize embedding model using FastEmbed
        logger.info(f"Initializing FastEmbed with model: {embedding_model}")
        embed_model = FastEmbedEmbedding(model_name=embedding_model)
        
        # Configure LlamaIndex settings
        Settings.embed_model = embed_model
        Settings.chunk_size = chunk_size
        Settings.chunk_overlap = chunk_overlap
        
        # Initialize vector store with hybrid search
        logger.info(f"Initializing Qdrant vector store with hybrid={enable_hybrid}")
        self.vector_store = QdrantVectorStore(
            collection_name=collection_name,
            client=self.client,
            aclient=self.aclient,
            enable_hybrid=enable_hybrid,
            fastembed_sparse_model=fastembed_sparse_model if enable_hybrid else None,
            batch_size=batch_size,
        )
        
        self.storage_context = StorageContext.from_defaults(
            vector_store=self.vector_store
        )
        
        self.index: Optional[VectorStoreIndex] = None
        
    def create_index(self, documents: List[Document]) -> VectorStoreIndex:
        """
        Create index from documents.
        
        Args:
            documents: List of documents to index
            
        Returns:
            VectorStoreIndex
        """
        logger.info(f"Creating index from {len(documents)} documents")
        
        self.index = VectorStoreIndex.from_documents(
            documents,
            storage_context=self.storage_context,
            show_progress=True,
        )
        
        logger.info("Index created successfully")
        return self.index
    
    async def acreate_index(self, documents: List[Document]) -> VectorStoreIndex:
        """
        Asynchronously create index from documents.
        
        Args:
            documents: List of documents to index
            
        Returns:
            VectorStoreIndex
        """
        logger.info(f"Creating index asynchronously from {len(documents)} documents")
        
        self.index = VectorStoreIndex.from_documents(
            documents,
            storage_context=self.storage_context,
            show_progress=True,
            use_async=True,
        )
        
        logger.info("Index created successfully")
        return self.index
    
    def add_documents(self, documents: List[Document]) -> None:
        """
        Add documents to existing index.
        
        Args:
            documents: List of documents to add
        """
        if self.index is None:
            logger.info("No existing index, creating new one")
            self.create_index(documents)
        else:
            logger.info(f"Adding {len(documents)} documents to existing index")
            for doc in documents:
                self.index.insert(doc)
            logger.info("Documents added successfully")
    
    def load_index(self) -> VectorStoreIndex:
        """
        Load existing index from Qdrant.
        
        Returns:
            VectorStoreIndex
        """
        logger.info(f"Loading index from collection: {self.collection_name}")
        
        self.index = VectorStoreIndex.from_vector_store(
            vector_store=self.vector_store,
        )
        
        logger.info("Index loaded successfully")
        return self.index
    
    def get_index(self) -> Optional[VectorStoreIndex]:
        """
        Get the current index.
        
        Returns:
            VectorStoreIndex or None
        """
        return self.index
    
    def collection_exists(self) -> bool:
        """
        Check if collection exists in Qdrant.
        
        Returns:
            True if collection exists, False otherwise
        """
        try:
            collections = self.client.get_collections().collections
            return any(c.name == self.collection_name for c in collections)
        except Exception as e:
            logger.error(f"Error checking collection existence: {str(e)}")
            return False
    
    def delete_collection(self) -> None:
        """Delete the collection from Qdrant."""
        logger.info(f"Deleting collection: {self.collection_name}")
        self.client.delete_collection(self.collection_name)
        logger.info("Collection deleted successfully")

