# RAG System with LlamaIndex, Qdrant, and Docling

A comprehensive Retrieval-Augmented Generation (RAG) system using:
- **LlamaIndex** for orchestration
- **Qdrant** for hybrid vector search (dense + sparse)
- **Docling** for advanced document parsing
- **BGE (BAAI/bge-base-en-v1.5)** for dense embeddings
- **FastEmbed BM25** for sparse embeddings
- **OpenAI** for question answering
- **FastAPI** for REST API endpoints

## Features

- ✅ **Agentic Retrieval**: Uses LlamaIndex OpenAI agent for intelligent, reasoning-based retrieval
- ✅ **Multiple Collections**: Support for multiple isolated document collections
- ✅ **Hybrid Search**: Combines dense (BGE) and sparse (BM25) embeddings for superior retrieval
- ✅ **Advanced Document Parsing**: Uses Docling for high-quality document extraction
- ✅ **Multiple Ingestion Methods**: File upload, local file path, and URL ingestion
- ✅ **Async Support**: Fully async API for better performance
- ✅ **Docker Compose**: Easy deployment with containerized services
- ✅ **Modular Architecture**: Separate modules for ingestion, query, and API layers

## Architecture

```
rag_system/
├── config/          # Configuration and settings
├── ingestion/       # Document parsing and indexing
├── query/           # Query engine with hybrid search
└── api/             # FastAPI endpoints
```

## Prerequisites

- Python 3.9+
- Docker and Docker Compose (for Qdrant and Docling)
- OpenAI API key

## Quick Start

### 1. Clone and Setup

```bash
cd tdcxRAG
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file and add your OpenAI API key:

```bash
cp .env.example .env
```

Edit `.env` and set your OpenAI API key:
```
RAG_OPENAI_API_KEY=your_openai_api_key_here
```

### 3. Start Docker Services

Start Qdrant and Docling services:

```bash
docker-compose up -d
```

Verify services are running:
- Qdrant UI: http://localhost:6335/dashboard
- Docling API: http://localhost:5002/docs
- Docling UI: http://localhost:5002/ui

### 4. Start the RAG API

```bash
python main.py
```

The API will be available at:
- API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- OpenAPI Schema: http://localhost:8000/openapi.json

## API Endpoints

### Health Check

```bash
curl http://localhost:8000/health
```

### Ingestion

#### Ingest from URL
```bash
# Ingest to default collection
curl -X POST "http://localhost:8000/api/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://arxiv.org/pdf/2307.09288.pdf"
  }'

# Ingest to specific collection
curl -X POST "http://localhost:8000/api/ingest/url" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://arxiv.org/pdf/2307.09288.pdf",
    "collection_name": "research_papers"
  }'
```

#### Ingest from Local File
```bash
# Ingest to default collection
curl -X POST "http://localhost:8000/api/ingest/file" \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "/path/to/your/document.pdf"
  }'

# Ingest to specific collection
curl -X POST "http://localhost:8000/api/ingest/file" \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "/path/to/your/document.pdf",
    "collection_name": "company_docs"
  }'
```

#### Upload and Ingest File
```bash
# Ingest to default collection
curl -X POST "http://localhost:8000/api/ingest/upload" \
  -F "file=@/path/to/your/document.pdf"

# Ingest to specific collection
curl -X POST "http://localhost:8000/api/ingest/upload" \
  -F "file=@/path/to/your/document.pdf" \
  -F "collection_name=legal_docs"
```

### Query

#### Agentic Retrieval (Recommended)
```bash
# Query default collection
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the main topic of the document?",
    "use_agent": true
  }'

# Query specific collection
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the main findings?",
    "collection_name": "research_papers",
    "use_agent": true
  }'
```

#### Direct Retrieval
```bash
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the main topic of the document?",
    "collection_name": "company_docs",
    "similarity_top_k": 5,
    "sparse_top_k": 12,
    "alpha": 0.5,
    "mode": "hybrid",
    "use_agent": false
  }'
```

Query parameters:
- `query` (required): Your question
- `collection_name` (optional): Collection to query (default: "documents")
- `use_agent` (optional): Use agentic retrieval with OpenAI agent (default: true)
- `similarity_top_k` (optional): Number of final results (default: 5)
- `sparse_top_k` (optional): Number of results from each retriever (default: 12)
- `alpha` (optional): Fusion weight (default: 0.5)
- `mode` (optional): "hybrid", "default", or "sparse" (default: "hybrid")

### Collection Management

#### List All Collections
```bash
curl http://localhost:8000/api/collections
```

Response example:
```json
{
  "collections": [
    {
      "name": "documents",
      "vectors_count": 150,
      "points_count": 150
    },
    {
      "name": "research_papers",
      "vectors_count": 200,
      "points_count": 200
    }
  ],
  "total": 2
}
```

#### Check Collection Status
```bash
# Check default collection
curl http://localhost:8000/api/collection/status

# Check specific collection
curl "http://localhost:8000/api/collection/status?collection_name=research_papers"
```

#### Delete Collection
```bash
# Delete default collection
curl -X DELETE http://localhost:8000/api/collection

# Delete specific collection
curl -X DELETE "http://localhost:8000/api/collection?collection_name=research_papers"
```

## Configuration

All configuration is done through environment variables in the `.env` file:

| Variable | Description | Default |
|----------|-------------|---------|
| `RAG_OPENAI_API_KEY` | OpenAI API key | *required* |
| `RAG_OPENAI_MODEL` | OpenAI model for QA | gpt-4 |
| `RAG_QDRANT_HOST` | Qdrant host | localhost |
| `RAG_QDRANT_PORT` | Qdrant port | 6335 |
| `RAG_DOCLING_HOST` | Docling host | localhost |
| `RAG_DOCLING_PORT` | Docling port | 5002 |
| `RAG_EMBEDDING_MODEL` | BGE model name | BAAI/bge-base-en-v1.5 |
| `RAG_ENABLE_HYBRID` | Enable hybrid search | true |
| `RAG_CHUNK_SIZE` | Chunk size (tokens) | 512 |
| `RAG_CHUNK_OVERLAP` | Chunk overlap (tokens) | 50 |
| `RAG_USE_MARKDOWN_SPLITTER` | Use markdown-aware chunking | true |
| `RAG_SIMILARITY_TOP_K` | Top K results | 5 |
| `RAG_SPARSE_TOP_K` | Sparse top K | 12 |
| `RAG_ALPHA` | Hybrid fusion alpha | 0.5 |
| `RAG_USE_AGENTIC_RETRIEVAL` | Use agentic retrieval | true |

## Understanding Agentic Retrieval

**Agentic Retrieval** uses a ReAct (Reasoning + Acting) agent that can:
- **Reason** about your query and break down complex questions
- **Decide** when and how to use the retrieval tool
- **Iterate** on searches to find the best information
- **Synthesize** information from multiple retrievals

The agent has access to a document search tool powered by hybrid search, allowing it to intelligently query the knowledge base multiple times if needed.

### Example Agent Workflow:
```
User Query: "Compare the training methods of Llama1 and Llama2"

Agent Reasoning:
1. "I need to find information about Llama1 training"
   → Search: "Llama1 training methodology"
2. "Now I need Llama2 training information"
   → Search: "Llama2 training approach"
3. "Let me synthesize the comparison"
   → Generates comprehensive answer
```

## Understanding Markdown-Aware Chunking

Since Docling returns documents in markdown format with preserved structure, the system uses **MarkdownNodeParser** to intelligently chunk documents:

### How It Works:
1. **Structure Preservation**: Respects markdown headings (`#`, `##`, `###`), sections, and hierarchy
2. **Semantic Boundaries**: Chunks naturally break at logical document sections
3. **Size Constraints**: Secondary `SentenceSplitter` ensures chunks don't exceed `chunk_size` (512 tokens)
4. **Metadata Retention**: Each chunk preserves source file metadata and section context

### Benefits:
- ✅ Better retrieval accuracy (chunks contain complete thoughts/sections)
- ✅ Improved context for LLM (sections are self-contained)
- ✅ Preserves document hierarchy
- ✅ Respects tables, code blocks, and lists

### Example:
```markdown
# Introduction
This is an introduction...

## Methods
### Data Collection
We collected data from...

### Analysis
The analysis showed...
```

This creates logical chunks:
- Chunk 1: Introduction section
- Chunk 2: Data Collection subsection  
- Chunk 3: Analysis subsection

## Understanding Hybrid Search

Hybrid search (used by the agent's retrieval tool) combines two types of embeddings:

1. **Dense Embeddings (BGE)**: Capture semantic meaning across the entire text
2. **Sparse Embeddings (BM25)**: Capture specific keywords and terms

The system retrieves `sparse_top_k` results from each method (e.g., 12 dense + 12 sparse = 24 total), then uses Relative Score Fusion to combine and rank them, returning the top `similarity_top_k` results (e.g., 5).

## Python Usage Example

```python
import asyncio
from rag_system.config.settings import settings
from rag_system.ingestion.document_parser import DoclingParser
from rag_system.ingestion.indexer import QdrantIndexer
from rag_system.query.query_engine import QueryEngine

async def main():
    # Initialize parser
    parser = DoclingParser(docling_url=settings.docling_url)
    
    # Parse document
    documents = await parser.parse_url("https://arxiv.org/pdf/2307.09288.pdf")
    
    # Initialize indexer
    indexer = QdrantIndexer(
        qdrant_host=settings.qdrant_host,
        qdrant_port=settings.qdrant_port,
        collection_name=settings.qdrant_collection_name,
        embedding_model=settings.embedding_model,
        enable_hybrid=settings.enable_hybrid,
    )
    
    # Create index
    index = await indexer.acreate_index(documents)
    
    # Initialize query engine with agentic retrieval
    query_engine = QueryEngine(
        index=index,
        openai_api_key=settings.openai_api_key,
        openai_model=settings.openai_model,
        similarity_top_k=5,
        sparse_top_k=12,
        use_agentic=True,  # Enable agentic retrieval
    )
    
    # Query with agent (default)
    result = await query_engine.aquery("What is this document about?")
    print(f"Response: {result['response']}")
    print(f"Mode: {result['mode']}")  # 'agentic'
    print(f"Sources: {len(result['sources'])}")
    
    # Or query directly without agent
    result_direct = await query_engine.aquery(
        "What is this document about?", 
        use_agent=False
    )
    print(f"Mode: {result_direct['mode']}")  # 'direct'

if __name__ == "__main__":
    asyncio.run(main())
```

## Docker Services

### Qdrant
- Container: `tdcx-rag-qdrant`
- Host Ports: 6335 (HTTP), 6336 (gRPC)
- Container Ports: 6333 (HTTP), 6334 (gRPC)
- Dashboard: http://localhost:6335/dashboard
- Data persisted in Docker volume

### Docling
- Container: `tdcx-rag-docling`
- Host Port: 5002
- Container Port: 5001
- API Docs: http://localhost:5002/docs
- UI: http://localhost:5002/ui
- CPU-optimized version

## Troubleshooting

### Services not starting
```bash
# Check service logs
docker-compose logs qdrant
docker-compose logs docling

# Restart services
docker-compose restart
```

### Collection already exists error
```bash
# Delete the collection via API
curl -X DELETE http://localhost:8000/api/collection

# Or via Qdrant directly
curl -X DELETE http://localhost:6335/collections/documents
```

### OpenAI API errors
- Verify your API key in `.env`
- Check your OpenAI account has credits
- Ensure the model name is correct (gpt-4, gpt-3.5-turbo, etc.)

## Development

### Running tests
```bash
# TODO: Add tests
pytest
```

### Code formatting
```bash
pip install black isort
black rag_system/
isort rag_system/
```

## License

MIT License

## References

- [LlamaIndex Documentation](https://docs.llamaindex.ai/)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [Docling Documentation](https://github.com/docling-project/docling-serve)
- [BGE Embeddings](https://huggingface.co/BAAI/bge-base-en-v1.5)

