# API Reference

## Base URL
```
http://localhost:8000
```

## Health Check

### GET /health
Check if the API is running.

```bash
curl http://localhost:8000/health
```

## Document Ingestion

The system provides three flexible methods for ingesting documents into your knowledge base.

### POST /api/ingest/url
Ingest a document from a URL.

**Parameters:**
- `url` (string, required): URL of the document
- `collection_name` (string, optional): Collection name (default: "documents")

**Example:**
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

### POST /api/ingest/file
Ingest a document from a local file path.

**Parameters:**
- `file_path` (string, required): Local file system path
- `collection_name` (string, optional): Collection name (default: "documents")

**Example:**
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

### POST /api/ingest/upload
Upload and ingest a document file.

**Parameters:**
- `file` (file, required): File to upload
- `collection_name` (string, optional): Collection name (default: "documents")

**Example:**
```bash
# Ingest to default collection
curl -X POST "http://localhost:8000/api/ingest/upload" \
  -F "file=@/path/to/your/document.pdf"

# Ingest to specific collection
curl -X POST "http://localhost:8000/api/ingest/upload" \
  -F "file=@/path/to/your/document.pdf" \
  -F "collection_name=legal_docs"
```

## Query

### POST /api/query
Query the knowledge base with either agentic or direct retrieval.

**Parameters:**
- `query` (string, required): Your question
- `collection_name` (string, optional): Collection to query (default: "documents")
- `use_agent` (boolean, optional): Use agentic retrieval (default: true)
- `similarity_top_k` (integer, optional): Number of final results (default: 5)
- `sparse_top_k` (integer, optional): Number of results from each retriever (default: 12)
- `alpha` (float, optional): Fusion weight (default: 0.5)
- `mode` (string, optional): "hybrid", "default", or "sparse" (default: "hybrid")

**Agentic Retrieval Example:**
```bash
# Query default collection with agent
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the main topic of the document?",
    "use_agent": true
  }'

# Query specific collection with agent
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the main findings?",
    "collection_name": "research_papers",
    "use_agent": true
  }'
```

**Direct Retrieval Example:**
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

## Collection Management

### GET /api/collections
List all available collections.

**Example:**
```bash
curl http://localhost:8000/api/collections
```

**Response:**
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

### GET /api/collection/status
Check the status of a collection.

**Parameters:**
- `collection_name` (string, optional): Collection name (default: "documents")

**Example:**
```bash
# Check default collection
curl http://localhost:8000/api/collection/status

# Check specific collection
curl "http://localhost:8000/api/collection/status?collection_name=research_papers"
```

### DELETE /api/collection
Delete a collection.

**Parameters:**
- `collection_name` (string, optional): Collection name (default: "documents")

**Example:**
```bash
# Delete default collection
curl -X DELETE http://localhost:8000/api/collection

# Delete specific collection
curl -X DELETE "http://localhost:8000/api/collection?collection_name=research_papers"
```

