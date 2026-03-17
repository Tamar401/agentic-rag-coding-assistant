"""
RAG Project - Retrieval-Augmented Generation
=============================================

Modules:
- data_loader: Loading and chunking documentation files
- embeddings: Creating embeddings using Cohere
- vector_store: Managing vector store (Pinecone integration)
- retriever: Retrieving relevant chunks and postprocessing
- llm: LLM synthesis for answer generation
- app: Gradio interface
"""

__version__ = "0.1.0"
__all__ = [
    "data_loader",
    "embeddings",
    "vector_store",
    "retriever",
    "llm",
    "app",
]
