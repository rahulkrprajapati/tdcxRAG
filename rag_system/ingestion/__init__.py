"""Ingestion module for document processing and indexing."""

from .document_parser import DoclingParser
from .indexer import QdrantIndexer

__all__ = ["DoclingParser", "QdrantIndexer"]

