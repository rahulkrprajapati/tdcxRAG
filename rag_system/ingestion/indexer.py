"""Indexer for storing documents in Qdrant with hybrid search."""

import logging
from typing import List, Optional
from llama_index.core import VectorStoreIndex, StorageContext, Settings
from llama_index.core.schema import Document
from llama_index.core.node_parser import MarkdownNodeParser, SentenceSplitter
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
        use_markdown_splitter: bool = True,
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
            chunk_size: Size of text chunks (for secondary splitter)
            chunk_overlap: Overlap between chunks (for secondary splitter)
            use_markdown_splitter: Use MarkdownNodeParser for structure-aware chunking
        """
        self.collection_name = collection_name
        self.enable_hybrid = enable_hybrid
        self.use_markdown_splitter = use_markdown_splitter
        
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
        
        # Configure node parser based on strategy
        if use_markdown_splitter:
            logger.info("Using MarkdownNodeParser for structure-aware chunking")
            # Don't set global node parser, we'll use it manually
            # Just create the secondary splitter for size constraints
            self.secondary_splitter = SentenceSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
        else:
            logger.info("Using default SentenceSplitter")
            Settings.node_parser = SentenceSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
            self.secondary_splitter = None
        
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
        
        # Ensure collection exists
        self._ensure_collection_exists()
        
    def create_index(self, documents: List[Document], batch_size: int = 10) -> VectorStoreIndex:
        """
        Create index from documents.
        
        Args:
            documents: List of documents to index
            
        Returns:
            VectorStoreIndex
        """
        logger.info(f"Creating index from {len(documents)} documents with batch_size={batch_size}")
        
        if len(documents) == 0:
            logger.warning("No documents to index!")
            raise ValueError("Cannot create index from 0 documents")
        
        # If using markdown splitter with secondary parser
        if self.use_markdown_splitter and self.secondary_splitter:
            logger.info("Applying markdown-aware chunking with size constraints")
            # First, parse with markdown parser (respects structure)
            from llama_index.core.node_parser import MarkdownNodeParser
            markdown_parser = MarkdownNodeParser()
            nodes = markdown_parser.get_nodes_from_documents(documents)
            
            # Then apply secondary splitter to ensure size constraints
            final_nodes = []
            for node in nodes:
                # Check if node is too large
                if len(node.get_content()) > Settings.chunk_size * 4:  # rough token estimate
                    # Split large nodes further
                    sub_nodes = self.secondary_splitter.get_nodes_from_documents(
                        [Document(text=node.get_content(), metadata=node.metadata)]
                    )
                    final_nodes.extend(sub_nodes)
                else:
                    final_nodes.append(node)
            
            logger.info(f"Created {len(final_nodes)} nodes from {len(documents)} documents")
            
            self.index = VectorStoreIndex(
                nodes=final_nodes,
                storage_context=self.storage_context,
                show_progress=True,
            )
        else:
            # Use default parsing
            self.index = VectorStoreIndex.from_documents(
                documents,
                storage_context=self.storage_context,
                show_progress=True,
            )
        
        logger.info("Index created successfully")
        return self.index
    
    async def acreate_index(self, documents: List[Document], batch_size: int = 10) -> VectorStoreIndex:
        """
        Asynchronously create index from documents with parallel batch processing.
        
        Args:
            documents: List of documents to index
            batch_size: Number of documents to process in parallel batches
            
        Returns:
            VectorStoreIndex
        """
        logger.info(f"Creating index asynchronously from {len(documents)} documents with batch_size={batch_size}")
        
        if len(documents) == 0:
            logger.warning("No documents to index!")
            # Return empty index or raise error
            raise ValueError("Cannot create index from 0 documents")
        
        # If using markdown splitter with secondary parser
        if self.use_markdown_splitter and self.secondary_splitter:
            logger.info("Applying markdown-aware chunking with size constraints")
            # First, parse with markdown parser (respects structure)
            from llama_index.core.node_parser import MarkdownNodeParser
            markdown_parser = MarkdownNodeParser()
            nodes = markdown_parser.get_nodes_from_documents(documents)
            
            # Then apply secondary splitter to ensure size constraints
            final_nodes = []
            for node in nodes:
                # Check if node is too large
                if len(node.get_content()) > Settings.chunk_size * 4:  # rough token estimate
                    # Split large nodes further
                    sub_nodes = self.secondary_splitter.get_nodes_from_documents(
                        [Document(text=node.get_content(), metadata=node.metadata)]
                    )
                    final_nodes.extend(sub_nodes)
                else:
                    final_nodes.append(node)
            
            logger.info(f"Created {len(final_nodes)} nodes from {len(documents)} documents")
            
            # Create index with parallel batch processing
            self.index = VectorStoreIndex(
                nodes=final_nodes,
                storage_context=self.storage_context,
                show_progress=True,
                use_async=True,
            )
        else:
            # Use default parsing with async
            self.index = VectorStoreIndex.from_documents(
                documents,
                storage_context=self.storage_context,
                show_progress=True,
                use_async=True,
            )
        
        logger.info(f"Index created successfully with {len(self.index.docstore.docs)} nodes")
        return self.index
    
    def add_documents(self, documents: List[Document], batch_size: int = 10) -> None:
        """
        Add documents to existing index in parallel batches.
        
        Args:
            documents: List of documents to add
            batch_size: Number of documents to process in parallel
        """
        if len(documents) == 0:
            logger.warning("No documents to add")
            return
        
        # Check if collection still exists (might have been deleted)
        if self.index is not None and not self.collection_exists():
            logger.warning(f"Collection '{self.collection_name}' was deleted. Creating new index.")
            self.index = None
            
        if self.index is None:
            logger.info("No existing index, creating new one")
            self.create_index(documents, batch_size=batch_size)
        else:
            logger.info(f"Adding {len(documents)} documents to existing index in batches of {batch_size}")
            
            # Process nodes in batches for better performance
            if self.use_markdown_splitter and self.secondary_splitter:
                from llama_index.core.node_parser import MarkdownNodeParser
                markdown_parser = MarkdownNodeParser()
                nodes = markdown_parser.get_nodes_from_documents(documents)
                
                final_nodes = []
                for node in nodes:
                    if len(node.get_content()) > Settings.chunk_size * 4:
                        sub_nodes = self.secondary_splitter.get_nodes_from_documents(
                            [Document(text=node.get_content(), metadata=node.metadata)]
                        )
                        final_nodes.extend(sub_nodes)
                    else:
                        final_nodes.append(node)
                
                # Insert nodes in batches
                for i in range(0, len(final_nodes), batch_size):
                    batch = final_nodes[i:i + batch_size]
                    for node in batch:
                        self.index.insert_nodes([node])
                    logger.info(f"Inserted batch {i//batch_size + 1}/{(len(final_nodes)-1)//batch_size + 1}")
            else:
                # Default insertion
                for i, doc in enumerate(documents):
                    self.index.insert(doc)
                    if (i + 1) % batch_size == 0:
                        logger.info(f"Inserted {i + 1}/{len(documents)} documents")
                        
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
    
    def _ensure_collection_exists(self):
        """Ensure the collection exists in Qdrant, create if it doesn't."""
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == self.collection_name for c in collections)
            
            if not exists:
                logger.info(f"Collection '{self.collection_name}' does not exist. It will be created on first insert.")
            else:
                logger.info(f"Collection '{self.collection_name}' already exists. Will reuse it.")
                
        except Exception as e:
            logger.warning(f"Error checking collection: {str(e)}")
    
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

