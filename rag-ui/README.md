# TDCX RAG Chatbot UI

A modern, dark-themed chat interface for testing the TDCX RAG (Retrieval-Augmented Generation) system.

## Features

- 🎨 Modern dark-themed UI inspired by contemporary chat interfaces
- 💬 Real-time conversation with the RAG backend
- 📊 Source display with relevance scores
- 🔄 Toggle between agent and non-agent modes
- 📝 Configurable collection names
- 🎯 Expandable source cards with metadata
- ⚡ Built with Next.js 14, TypeScript, and Tailwind CSS

## Prerequisites

- Node.js 18+ or pnpm
- RAG backend running on `http://localhost:8000`

## Getting Started

1. Install dependencies:

```bash
pnpm install
```

2. Start the development server:

```bash
pnpm dev
```

3. Open [http://localhost:3000](http://localhost:3000) in your browser

## Configuration

The UI allows you to configure:

- **Collection Name**: Choose which collection to query (default: "test")
- **Use Agent**: Toggle between agentic and standard RAG modes

## Backend API

The UI expects the backend API to be available at `http://localhost:8000/api/query` with the following request format:

```json
{
  "query": "Your question here",
  "collection_name": "test",
  "use_agent": true
}
```

Expected response format:

```json
{
  "response": "Answer text",
  "sources": [
    {
      "text": "Source text",
      "score": 0.85,
      "metadata": {
        "source": "https://example.com/doc.pdf",
        "filename": "doc.pdf",
        "status": "success",
        "processing_time": 1.23,
        "header_path": "/"
      }
    }
  ],
  "query": "Your question here",
  "mode": "agentic"
}
```

## Project Structure

```
rag-ui/
├── app/
│   ├── globals.css          # Global styles
│   ├── layout.tsx           # Root layout
│   └── page.tsx             # Home page
├── components/
│   ├── ChatInterface.tsx    # Main chat component
│   ├── MessageBubble.tsx    # Message display component
│   └── SourceCard.tsx       # Source card component
├── public/
│   └── images/
│       └── tdcxLogo.png     # TDCX logo
└── package.json
```

## Technologies

- **Next.js 14** - React framework with App Router
- **TypeScript** - Type safety
- **Tailwind CSS** - Utility-first CSS framework
- **React Hooks** - State management

## License

Proprietary - TDCX

