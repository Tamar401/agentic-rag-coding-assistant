# Cursor Example - RAG System Documentation

## What is RAG?

Retrieval-Augmented Generation (RAG) is a technique that combines:

1. **Retrieval** - Finding relevant documents
2. **Augmentation** - Adding context to the query
3. **Generation** - Creating answers with LLM

## RAG Pipeline

```
Documents → Embedding → Vector Store → Query → Retrieval → LLM → Answer
```

## Three Stages

- **Stage A (MVP)**: Basic LlamaIndex + Cohere + Pinecone
- **Stage B (Event-Driven)**: Observable workflow with audit trail
- **Stage C (Hybrid)**: Semantic + Structured query routing

## Implementation Details

The system loads markdown files from agentic tool folders:
- `.cursor/` - Cursor integration
- `.claude/` - Claude integration  
- `.kiro/` - Kiro integration

Each file is parsed into chunks, embedded, and stored in Pinecone vector database.
