# TDCX Chat with Docs

A production-ready Retrieval-Augmented Generation (RAG) system built with microservices architecture for intelligent document question-answering.

![TDCX Chat with Docs UI](screens/Capture-2025-11-04-170949.png)

## Overview

TDCX Chat with Docs enables you to ingest documents from multiple sources and query them using advanced AI-powered retrieval. The system leverages a microservices architecture with specialized components for document processing, vector storage, and intelligent query orchestration.

## Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        UI[React UI<br/>Next.js]
        API_CLIENT[API Client]
    end
    
    subgraph "Orchestration Layer<br/>(Python/FastAPI)"
        API[RAG API<br/>FastAPI Endpoints]
        QUERY[Query Engine<br/>Agent & Hybrid Search]
        INGEST[Ingestion Pipeline<br/>Document Processing]
    end
    
    subgraph "Microservices Layer"
        DOCLING[Docling Service<br/>Document Parser<br/>Docker Container]
        QDRANT[Qdrant<br/>Vector Database<br/>Docker Container]
    end
    
    subgraph "AI/ML Models"
        OPENAI[OpenAI<br/>GPT-4.1-mini]
        BGE[BGE Embeddings<br/>FastEmbed/CPU]
        BM25[BM25 Sparse<br/>FastEmbed]
    end
    
    UI -->|HTTP| API
    API_CLIENT -->|HTTP| API
    API --> INGEST
    API --> QUERY
    
    INGEST -->|Parse Documents| DOCLING
    INGEST -->|Store Vectors| QDRANT
    INGEST --> BGE
    INGEST --> BM25
    
    QUERY -->|Retrieve| QDRANT
    QUERY -->|Generate Answer| OPENAI
    
    DOCLING -->|Markdown Output| INGEST
    QDRANT -->|Hybrid Results| QUERY
    
    style DOCLING fill:#e1f5ff
    style QDRANT fill:#e1f5ff
    style API fill:#fff4e1
    style QUERY fill:#fff4e1
    style INGEST fill:#fff4e1
    style UI fill:#f0f0f0
```

## Key Features

### 🎯 Intelligent Retrieval
- **Agentic Mode**: ReAct-based agent that reasons about queries and performs multi-step retrieval
- **Direct Mode**: Fast single-pass retrieval for straightforward questions
- **Hybrid Search**: Combines dense (semantic) and sparse (keyword) embeddings for superior accuracy

### 📄 Flexible Document Ingestion
Three ingestion methods to fit any workflow:
1. **URL Ingestion**: Ingest documents directly from web URLs
2. **File Path Ingestion**: Process documents from local file system
3. **File Upload**: Upload documents via API multipart form

### 🗂️ Multiple Knowledge Bases
- Create and manage separate Qdrant collections
- Organize documents by project, department, or topic
- Query specific collections independently
- Isolate tenant-specific data

### 🏗️ Microservices Architecture

#### **Docling Service** (Dockerized)
Specialized document parsing service with:
- **OCR Support**: Extract text from scanned documents and images
- **Multi-Format**: PDF, DOCX, PPTX, HTML, and more
- **Smart Parsing**: Preserves document structure, tables, and formatting
- **Markdown Output**: Clean, structured output for intelligent chunking

#### **Qdrant Service** (Dockerized)
High-performance vector database:
- Dense vector search (BGE embeddings)
- Sparse vector search (BM25)
- Hybrid search with score fusion
- Persistent storage

#### **API Orchestration Layer**
Python/FastAPI service that:
- Coordinates document ingestion pipeline
- Manages query engine with agent capabilities
- Handles collection lifecycle
- Exposes REST API endpoints

### 🧠 Smart Document Processing
- **Markdown-Aware Chunking**: Intelligently splits documents based on headings, subheadings, and sections
- **Structure Preservation**: Maintains document hierarchy for better context
- **Semantic Boundaries**: Chunks align with logical document sections
- **CPU-Optimized Embeddings**: BGE model via FastEmbed library runs efficiently on CPU

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Orchestration** | Python, FastAPI, LlamaIndex | API and pipeline coordination |
| **Document Parser** | Docling (Docker) | OCR, multi-format parsing, structure extraction |
| **Vector Database** | Qdrant (Docker) | Hybrid vector storage and search |
| **Embeddings** | BGE (BAAI/bge-base-en-v1.5) | Dense semantic embeddings via FastEmbed |
| **Sparse Embeddings** | BM25 (FastEmbed) | Keyword-based retrieval |
| **LLM** | OpenAI GPT-4/3.5 | Answer generation and agent reasoning |
| **UI** | Next.js, React, TypeScript | Demo web interface |

## Quick Start

### Prerequisites
- Python 3.9+ or Anaconda/Miniconda
- Docker and Docker Compose
- OpenAI API key

### Installation

```bash
# 1. Clone and setup environment (using conda - recommended)
cd tdcxRAG
conda env create -f environment.yml
conda activate tdcx-rag

# 2. Configure environment
cp env.example .env
# Edit .env and add your OpenAI API key

# 3. Start microservices
docker-compose up -d

# 4. Start API orchestration layer
python main.py

# 5. (Optional) Start UI
cd rag-ui
pnpm install
pnpm dev
```

### Access Points
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **UI**: http://localhost:3000
- **Qdrant Dashboard**: http://localhost:6335/dashboard
- **Docling API**: http://localhost:5002/docs

## Usage Examples

### Ingest Documents
```bash
# From URL
curl -X POST "http://localhost:8000/api/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/doc.pdf", "collection_name": "research"}'

# From file path
curl -X POST "http://localhost:8000/api/ingest/file" \
  -H "Content-Type: application/json" \
  -d '{"file_path": "/path/to/doc.pdf", "collection_name": "research"}'

# Upload file
curl -X POST "http://localhost:8000/api/ingest/upload" \
  -F "file=@document.pdf" \
  -F "collection_name=research"
```

### Query with Agentic Mode
```bash
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the key findings?",
    "collection_name": "research",
    "use_agent": true
  }'
```

### Query with Direct Mode
```bash
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the key findings?",
    "collection_name": "research",
    "use_agent": false,
    "similarity_top_k": 5
  }'
```

## Documentation

- [Setup and Installation](docs/setup-and-installation.md)
- [API Reference](docs/api-reference.md)
- [Architecture and Concepts](docs/architecture-and-concepts.md)

## Limitations and Future Enhancements

### Current Limitations

**UI Constraints**:
- The web UI is for demonstration purposes only
- Does not currently support file upload (use API endpoints instead)
- Limited to querying pre-ingested documents

**API Orchestration Layer**:
- Not yet dockerized (Qdrant and Docling are containerized)
- Future: Add Docker support for full containerized deployment

**Retrieval Pipeline**:
The following advanced retrieval techniques are not yet implemented:
- **Reranking**: Cross-encoder reranking for improved relevance
- **Recency Post-Processor**: Time-based document prioritization
- **Metadata Filtering**: Filter by document attributes
- **Citation Extraction**: Explicit source attribution in responses

### Planned Enhancements
- Dockerize API orchestration layer for complete containerization
- Add reranker support (e.g., BGE reranker, cross-encoders)
- Implement recency and metadata post-processors
- Add file upload support in UI
- Multi-modal support (images, charts)
- Streaming responses in UI

## Why These Technologies?

### Docling
- **OCR Capabilities**: Extract text from scanned documents and images
- **Multi-Format Support**: PDF, DOCX, PPTX, HTML, images, and more
- **Structure Preservation**: Maintains tables, headings, lists, and formatting
- **Markdown Output**: Clean, parseable format ideal for chunking by semantic sections

### BGE with FastEmbed
- **CPU-Optimized**: Runs efficiently without GPU requirements
- **High Quality**: State-of-the-art embedding model for semantic search
- **Fast Inference**: FastEmbed library provides optimized ONNX runtime
- **Cost Effective**: No GPU needed for production deployment

### Markdown-Based Chunking
- **Topic-Wise Chunks**: Split documents based on headings and subheadings
- **Semantic Coherence**: Each chunk contains complete thoughts/sections
- **Better Retrieval**: Semantically meaningful chunks improve search quality
- **Context Preservation**: Maintains document hierarchy for better understanding

## License

MIT License

## References

- [LlamaIndex Documentation](https://docs.llamaindex.ai/)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [Docling Documentation](https://github.com/docling-project/docling-serve)
- [BGE Embeddings](https://huggingface.co/BAAI/bge-base-en-v1.5)
- [FastEmbed](https://github.com/qdrant/fastembed)
