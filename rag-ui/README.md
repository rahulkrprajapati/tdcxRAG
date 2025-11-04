# TDCX RAG Chatbot UI

A modern, dark-themed chat interface for testing the TDCX RAG (Retrieval-Augmented Generation) system.

## Features

- 🎨 **Dark/Light Mode** - Toggle between dark and light themes with persistent preferences
- 💬 **Real-time Conversation** - Interactive chat with the RAG backend
- 📊 **Source Display** - View relevance scores and metadata for each source
- 🔄 **Agent Toggle** - Switch between agentic and standard RAG modes
- 📁 **Dynamic Collections** - Automatically populated dropdown with all available collections
- 🎯 **Expandable Source Cards** - Detailed view of document sources with relevance scores
- ⚡ **Modern Stack** - Built with Next.js 14, TypeScript, and Tailwind CSS
- 🎪 **Smooth Transitions** - Animated theme changes and interactions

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

The UI provides several configuration options:

- **Theme**: Toggle between dark and light modes (preference saved in localStorage)
- **Collection**: Select from available collections in your Qdrant database
- **Use Agent**: Toggle between agentic and standard RAG modes

### Theme Persistence

The theme preference is automatically saved to localStorage and will persist across sessions. The UI also respects your system's color scheme preference on first load.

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
│   ├── globals.css          # Global styles with theme variables
│   ├── layout.tsx           # Root layout with ThemeProvider
│   └── page.tsx             # Home page
├── components/
│   ├── ChatInterface.tsx    # Main chat component with theme support
│   ├── MessageBubble.tsx    # Message display component
│   └── SourceCard.tsx       # Source card component
├── contexts/
│   └── ThemeContext.tsx     # Theme management context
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

