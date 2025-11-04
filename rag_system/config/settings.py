"""Configuration settings for the RAG system."""

from pydantic import Field
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # OpenAI settings
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = Field(default="gpt-4.1-mini", description="OpenAI model for QA")
    openai_temperature: float = Field(default=0.1, description="OpenAI temperature")
    
    # Qdrant settings
    qdrant_host: str = Field(default="localhost", description="Qdrant host")
    qdrant_port: int = Field(default=6335, description="Qdrant port")
    qdrant_collection_name: str = Field(default="documents", description="Qdrant collection name")
    
    # Docling settings
    docling_host: str = Field(default="localhost", description="Docling host")
    docling_port: int = Field(default=5002, description="Docling port")
    docling_base_url: Optional[str] = Field(default=None, description="Docling base URL")
    
    # Embedding settings
    embedding_model: str = Field(default="BAAI/bge-base-en-v1.5", description="BGE embedding model")
    embedding_dimension: int = Field(default=768, description="Embedding dimension")
    
    # Hybrid search settings
    enable_hybrid: bool = Field(default=True, description="Enable hybrid search")
    fastembed_sparse_model: str = Field(default="Qdrant/bm25", description="FastEmbed sparse model")
    batch_size: int = Field(default=20, description="Batch size for embedding generation")
    
    # Chunking settings
    chunk_size: int = Field(default=512, description="Chunk size for text splitting")
    chunk_overlap: int = Field(default=50, description="Chunk overlap")
    use_markdown_splitter: bool = Field(default=True, description="Use markdown-aware chunking to preserve structure")
    
    # Query settings
    similarity_top_k: int = Field(default=5, description="Top K results to return")
    sparse_top_k: int = Field(default=12, description="Sparse top K for hybrid search")
    alpha: float = Field(default=0.5, description="Alpha for hybrid fusion")
    use_agentic_retrieval: bool = Field(default=True, description="Use agentic retrieval with ReAct agent")
    
    # API settings
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    api_title: str = Field(default="RAG System API", description="API title")
    api_description: str = Field(default="RAG System with LlamaIndex, Qdrant, and Docling", description="API description")
    api_version: str = Field(default="1.0.0", description="API version")
    
    class Config:
        env_file = ".env"
        env_prefix = "RAG_"
        case_sensitive = False

    @property
    def docling_url(self) -> str:
        """Get Docling URL."""
        if self.docling_base_url:
            return self.docling_base_url
        return f"http://{self.docling_host}:{self.docling_port}"


# Global settings instance
settings = Settings()

