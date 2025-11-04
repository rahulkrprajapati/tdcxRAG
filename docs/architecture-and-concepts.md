# Architecture and Concepts

## System Architecture

The system follows a modular architecture with clear separation of concerns:

```
rag_system/
├── config/          # Configuration and settings
├── ingestion/       # Document parsing and indexing
├── query/           # Query engine with hybrid search
└── api/             # FastAPI endpoints
```

## Agentic Retrieval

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

### Agent vs Direct Mode

**Agent Mode (use_agent=true):**
- Intelligent, reasoning-based retrieval
- Can perform multiple searches
- Better for complex, multi-part questions
- Synthesizes information from multiple sources

**Direct Mode (use_agent=false):**
- Single-pass retrieval
- Faster response time
- Better for simple, straightforward questions
- More control over retrieval parameters

## Markdown-Aware Chunking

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

## Hybrid Search

Hybrid search (used by the agent's retrieval tool) combines two types of embeddings:

1. **Dense Embeddings (BGE)**: Capture semantic meaning across the entire text
2. **Sparse Embeddings (BM25)**: Capture specific keywords and terms

The system retrieves `sparse_top_k` results from each method (e.g., 12 dense + 12 sparse = 24 total), then uses Relative Score Fusion to combine and rank them, returning the top `similarity_top_k` results (e.g., 5).

## Multiple Collections

The system supports creating and managing multiple isolated document collections (knowledge bases). This allows you to:

- Organize documents by topic, project, or department
- Query specific subsets of your knowledge base
- Maintain separation between different types of documents
- Create tenant-specific knowledge bases

Each collection is stored as a separate Qdrant collection with its own:
- Vector indices (dense and sparse)
- Metadata
- Document chunks

### Use Cases:
- **By Department**: `legal_docs`, `hr_policies`, `engineering_specs`
- **By Project**: `project_alpha`, `project_beta`
- **By Content Type**: `research_papers`, `product_manuals`, `meeting_notes`
- **By Customer/Tenant**: `customer_a_docs`, `customer_b_docs`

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

