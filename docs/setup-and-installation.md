# Setup and Installation

## Prerequisites

- Python 3.9+ or Anaconda/Miniconda
- Docker and Docker Compose (for Qdrant and Docling services)
- OpenAI API key

## Installation Steps

### 1. Clone and Setup Environment

**Option A: Using Conda (Recommended)**

An `environment.yml` file is provided for quick setup with all dependencies:

```bash
cd tdcxRAG
conda env create -f environment.yml
conda activate tdcx-rag
```

**Option B: Using pip and virtualenv**

```bash
cd tdcxRAG
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file and add your OpenAI API key:

```bash
cp env.example .env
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

### 5. Start the UI (Optional)

```bash
cd rag-ui
pnpm install
pnpm dev
```

The UI will be available at: http://localhost:3000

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

