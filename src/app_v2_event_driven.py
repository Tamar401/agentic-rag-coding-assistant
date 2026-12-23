"""
Event-Driven App v2
===================
Refactored version using event-driven architecture.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from core import (
    EventType,
    QueryReceivedEvent,
    Workflow,
    WorkflowBuilder,
    create_query_context,
)

from embeddings import EmbeddingsGenerator
from steps import (
    ReceiveQueryStep,
    CreateEmbeddingStep,
    VectorSearchStep,
    ValidateResultsStep,
    SynthesizeStep,
    ValidateAnswerStep,
)


def create_rag_workflow() -> Workflow:
    """
    Create the RAG workflow with all steps.
    
    Returns:
        Configured workflow
    """
    
    builder = WorkflowBuilder("RAG Event-Driven Pipeline")
    embedder = EmbeddingsGenerator()  # The query and the notes must share one embedder.
    
    # Add all steps
    builder.add_steps([
        ReceiveQueryStep(),
        CreateEmbeddingStep(embedder),
        VectorSearchStep(embedder),
        ValidateResultsStep(),
        SynthesizeStep(),
        ValidateAnswerStep(),
    ])
    
    return builder.build()


def process_query(query: str, workflow: Workflow = None) -> dict:
    """
    Process a query using the event-driven workflow.
    
    Args:
        query: User's query
        workflow: Existing workflow to reuse (optional)
        
    Returns:
        Dictionary with result
    """
    
    workflow = workflow or create_rag_workflow()
    
    # Create context
    context = create_query_context(query)
    
    # Create initial event
    initial_event = QueryReceivedEvent(query, context.query_id)
    
    # Execute workflow
    context = workflow.execute(initial_event, context)
    
    # Extract result
    result = {
        "query": query,
        "query_id": context.query_id,
        "status": context.status,
        "answer": context.answer,
        "confidence": context.answer_confidence,
        "sources": context.sources,
        "events": [e.event_type.value for e in context.events],
        "error_count": len(context.errors),
    }
    
    return result


def main():
    """Main entry point."""
    
    print("=" * 60)
    print("Event-Driven RAG System - Stage B")
    print("=" * 60)
    print()
    
    # Test queries
    test_queries = [
        "How do I install the system?",
        "What are the architecture decisions?",
        "What rules should I follow?",
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'='*60}")
        print(f"TEST {i}: {query}")
        print(f"{'='*60}")
        
        result = process_query(query)
        
        print(f"\nRESULT:")
        print(f"   Query ID: {result['query_id']}")
        print(f"   Status: {result['status']}")
        print(f"   Confidence: {result['confidence']:.2%}")
        print(f"   Events triggered: {len(result['events'])}")
        print(f"   Event chain: {' -> '.join(result['events'][:5])}")
        
        if result['answer']:
            print(f"\n   Answer: {result['answer'][:100]}...")
        
        if result['sources']:
            print(f"\n   Sources:")
            for source in result['sources']:
                print(f"      - {source.get('tool')}/{source.get('file')}")
        
        if result['error_count'] > 0:
            print(f"\n   ERRORS: {result['error_count']}")


if __name__ == "__main__":
    main()
