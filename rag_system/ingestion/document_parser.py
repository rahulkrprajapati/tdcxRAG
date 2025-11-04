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
            
            # Send file to Docling using multipart form data
            # Note: Docling expects 'files' (plural) as array
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                with open(file_path, "rb") as f:
                    files = {"files": (file_path_obj.name, f, "application/pdf")}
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
            
            # Determine proper mime type if not provided
            if mime_type is None:
                if filename.lower().endswith('.pdf'):
                    mime_type = "application/pdf"
                elif filename.lower().endswith(('.docx', '.doc')):
                    mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                elif filename.lower().endswith('.pptx'):
                    mime_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
                else:
                    mime_type = "application/octet-stream"
            
            # Note: Docling expects 'files' (plural) as array in multipart form-data
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                files = {"files": (filename, file_bytes, mime_type)}
                response = await client.post(
                    f"{self.docling_url}/v1/convert/file",
                    files=files
                )
                response.raise_for_status()
                
            result = response.json()
            documents = self._convert_to_documents(result, filename)
            
            logger.info(f"Successfully parsed {len(documents)} document chunks from {filename}")
            return documents
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error parsing {filename}: {e.response.status_code} - {e.response.text}")
            raise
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
            logger.debug(f"Docling result keys: {docling_result.keys() if isinstance(docling_result, dict) else 'list'}")
            
            # Docling response with single 'document' key
            if isinstance(docling_result, dict) and "document" in docling_result:
                doc_data = docling_result["document"]
                text_content = self._extract_content(doc_data)
                
                if text_content:
                    metadata = {
                        "source": source,
                        "filename": Path(source).name if not source.startswith("http") else source,
                    }
                    
                    # Add status and timing info
                    if "status" in docling_result:
                        metadata["status"] = docling_result["status"]
                    if "processing_time" in docling_result:
                        metadata["processing_time"] = docling_result["processing_time"]
                    
                    doc = Document(text=text_content, metadata=metadata)
                    documents.append(doc)
            
            # Docling v2 response structure (list of document results)
            elif isinstance(docling_result, list):
                for doc_result in docling_result:
                    text_content = self._extract_content(doc_result)
                    if text_content:
                        metadata = {
                            "source": source,
                            "filename": Path(source).name if not source.startswith("http") else source,
                        }
                        
                        if "name" in doc_result:
                            metadata["doc_name"] = doc_result["name"]
                        if "status" in doc_result:
                            metadata["status"] = doc_result["status"]
                        
                        doc = Document(text=text_content, metadata=metadata)
                        documents.append(doc)
            
            # Docling v1 style with 'documents' (plural)
            elif isinstance(docling_result, dict) and "documents" in docling_result:
                for doc_data in docling_result["documents"]:
                    text_content = self._extract_content(doc_data)
                    if text_content:
                        metadata = {
                            "source": source,
                            "filename": Path(source).name if not source.startswith("http") else source,
                        }
                        
                        if "metadata" in doc_data:
                            metadata.update(doc_data["metadata"])
                        
                        doc = Document(text=text_content, metadata=metadata)
                        documents.append(doc)
            
            # Direct content
            else:
                text_content = self._extract_content(docling_result)
                if text_content:
                    doc = Document(
                        text=text_content,
                        metadata={"source": source}
                    )
                    documents.append(doc)
            
            if not documents:
                logger.warning(f"No content extracted from Docling result. Keys: {docling_result.keys()}")
                logger.debug(f"Full response: {docling_result}")
                
        except Exception as e:
            logger.error(f"Error converting Docling result to documents: {str(e)}")
            logger.debug(f"Docling result that caused error: {docling_result}")
            raise
        
        return documents
    
    def _extract_content(self, doc_data: Dict[str, Any]) -> str:
        """
        Extract text content from a Docling document result.
        
        Args:
            doc_data: Document data from Docling
            
        Returns:
            Extracted text content
        """
        text_content = ""
        
        # Docling v2 specific content fields (priority order)
        if "md_content" in doc_data and doc_data["md_content"]:
            text_content = doc_data["md_content"]
        elif "html_content" in doc_data and doc_data["html_content"]:
            text_content = doc_data["html_content"]
        elif "text_content" in doc_data and doc_data["text_content"]:
            text_content = doc_data["text_content"]
        elif "json_content" in doc_data and doc_data["json_content"]:
            # If JSON content, try to extract text from it
            if isinstance(doc_data["json_content"], str):
                text_content = doc_data["json_content"]
            elif isinstance(doc_data["json_content"], dict):
                # Try to get text from JSON structure
                text_content = str(doc_data["json_content"])
        
        # Fallback: Try different possible content locations
        elif "output" in doc_data:
            output = doc_data["output"]
            # Prefer markdown format
            if "markdown" in output:
                text_content = output["markdown"]
            elif "md" in output:
                text_content = output["md"]
            elif "text" in output:
                text_content = output["text"]
            elif isinstance(output, str):
                text_content = output
        
        # Direct content fields (old format)
        elif "markdown" in doc_data:
            text_content = doc_data["markdown"]
        elif "md" in doc_data:
            text_content = doc_data["md"]
        elif "text" in doc_data:
            text_content = doc_data["text"]
        elif "content" in doc_data:
            text_content = doc_data["content"]
        
        return text_content.strip() if text_content else ""

