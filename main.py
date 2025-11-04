"""Main entry point for the RAG system API."""

import uvicorn
from rag_system.api.app import create_app
from rag_system.config.settings import settings

app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )

