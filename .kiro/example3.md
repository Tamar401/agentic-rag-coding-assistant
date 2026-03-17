# Kiro Example - Project Architecture

## Architecture Overview

```
┌─────────────┐
│  Documents  │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│    Chunking     │ (SimpleNodeParser)
└────────┬────────┘
         │
         ▼
┌──────────────────┐
│    Embedding     │ (Cohere)
└─────────┬────────┘
          │
          ▼
┌──────────────────────┐
│   Pinecone Store     │ (Vector DB)
└─────────┬────────────┘
          │
    Query │ (Similarity Search)
          │
          ▼
┌──────────────────┐
│    LLM Synthesis │ (OpenAI)
└──────────────────┘
```

## Components

### 1. Document Loader
- Reads MD files from .cursor, .claude, .kiro
- Preserves metadata (tool, file, path)

### 2. Node Parser
- Splits documents into chunks
- Default: 512 chars with 20-char overlap
- Maintains relationships between nodes

### 3. Embeddings
- Cohere embed-english-v3.0
- 1024-dimensional vectors
- Applied to all chunks

### 4. Vector Store
- Pinecone cloud database
- Stores vectors with metadata
- Enables semantic search

### 5. Retrieval
- Vector similarity search
- Returns top-k most relevant chunks
- Preserves source information

### 6. Synthesis
- OpenAI GPT-3.5-turbo
- Generates answer using context
- Includes source citations
