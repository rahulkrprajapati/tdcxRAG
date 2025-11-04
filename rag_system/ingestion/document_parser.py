"""Document parser using Docling service."""

import logging
import httpx
from typing import List, Optional, Dict, Any
from pathlib import Path
from llama_index.core.schema import Document

logger = logging.getLogger(__name__)


class DoclingParser:
    """Parser for documents using Docling service."""
    
    def __init__(self, docling_url: str, timeout: int = 300):
        """
        Initialize Docling parser.
        
        Args:
            docling_url: Base URL for Docling service
            timeout: Request timeout in seconds
        """
        self.docling_url = docling_url
        self.timeout = timeout
        self.convert_endpoint = f"{docling_url}/v1/convert/source"
        
    async def parse_file(self, file_path: str) -> List[Document]:
        """
        Parse a single file using Docling.
        
        Args:
            file_path: Path to the file to parse
            
        Returns:
            List of LlamaIndex Document objects
        """
        try:
            logger.info(f"Parsing file: {file_path}")
            
            # Read file
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            # Send file to Docling
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                with open(file_path, "rb") as f:
                    files = {"file": (file_path_obj.name, f, "application/octet-stream")}
                    response = await client.post(
                        f"{self.docling_url}/v1/convert/file",
                        files=files
                    )
                    response.raise_for_status()
                    
            result = response.json()
            documents = self._convert_to_documents(result, file_path)
            
            logger.info(f"Successfully parsed {len(documents)} document chunks from {file_path}")
            return documents
            
        except Exception as e:
            logger.error(f"Error parsing file {file_path}: {str(e)}")
            raise
    
    async def parse_url(self, url: str) -> List[Document]:
        """
        Parse a document from URL using Docling.
        
        Args:
            url: URL of the document to parse
            
        Returns:
            List of LlamaIndex Document objects
        """
        try:
            logger.info(f"Parsing URL: {url}")
            
            payload = {
                "sources": [{"kind": "http", "url": url}]
            }
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.convert_endpoint,
                    json=payload,
                    headers={"accept": "application/json", "Content-Type": "application/json"}
                )
                response.raise_for_status()
                
            result = response.json()
            documents = self._convert_to_documents(result, url)
            
            logger.info(f"Successfully parsed {len(documents)} document chunks from {url}")
            return documents
            
        except Exception as e:
            logger.error(f"Error parsing URL {url}: {str(e)}")
            raise
    
    async def parse_bytes(
        self, 
        file_bytes: bytes, 
        filename: str,
        mime_type: Optional[str] = None
    ) -> List[Document]:
        """
        Parse document from bytes using Docling.
        
        Args:
            file_bytes: Document bytes
            filename: Original filename
            mime_type: MIME type of the document
            
        Returns:
            List of LlamaIndex Document objects
        """
        try:
            logger.info(f"Parsing bytes for file: {filename}")
            
            if mime_type is None:
                mime_type = "application/octet-stream"
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                files = {"file": (filename, file_bytes, mime_type)}
                response = await client.post(
                    f"{self.docling_url}/v1/convert/file",
                    files=files
                )
                response.raise_for_status()
                
            result = response.json()
            documents = self._convert_to_documents(result, filename)
            
            logger.info(f"Successfully parsed {len(documents)} document chunks from {filename}")
            return documents
            
        except Exception as e:
            logger.error(f"Error parsing bytes for {filename}: {str(e)}")
            raise
    
    def _convert_to_documents(
        self, 
        docling_result: Dict[str, Any], 
        source: str
    ) -> List[Document]:
        """
        Convert Docling result to LlamaIndex Documents.
        
        Args:
            docling_result: Result from Docling API
            source: Source identifier (file path or URL)
            
        Returns:
            List of Document objects
        """
        documents = []
        
        try:
            # Extract text and metadata from Docling result
            # Docling returns structured data, we need to extract the text content
            if "documents" in docling_result:
                for doc_data in docling_result["documents"]:
                    # Extract markdown or text content
                    text_content = ""
                    
                    if "output" in doc_data:
                        if "markdown" in doc_data["output"]:
                            text_content = doc_data["output"]["markdown"]
                        elif "text" in doc_data["output"]:
                            text_content = doc_data["output"]["text"]
                    
                    if text_content:
                        metadata = {
                            "source": source,
                            "filename": Path(source).name if not source.startswith("http") else source,
                        }
                        
                        # Add additional metadata from Docling
                        if "metadata" in doc_data:
                            metadata.update(doc_data["metadata"])
                        
                        doc = Document(
                            text=text_content,
                            metadata=metadata
                        )
                        documents.append(doc)
            
            # Fallback: if no structured documents found, try to extract any text
            if not documents and "text" in docling_result:
                doc = Document(
                    text=docling_result["text"],
                    metadata={"source": source}
                )
                documents.append(doc)
                
        except Exception as e:
            logger.error(f"Error converting Docling result to documents: {str(e)}")
            # Create a single document with raw result as fallback
            doc = Document(
                text=str(docling_result),
                metadata={"source": source, "parse_error": str(e)}
            )
            documents.append(doc)
        
        return documents

