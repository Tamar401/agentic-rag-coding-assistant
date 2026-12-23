"""
Step 2: Create Embedding
========================
Converts query string to embedding vector.
"""

from typing import List

from core.event import Event, EventType
from core.step import TransformationStep
from embeddings import EmbeddingsGenerator


class CreateEmbeddingStep(TransformationStep):
    """
    Step 2: Create embedding for query.
    
    Input: embedding.requested
    Output: embedding.created
    """
    
    def __init__(self, embedder: EmbeddingsGenerator = None):
        super().__init__("CreateEmbedding")
        self.embedding_dimension = 1024
        
        self.embedder = embedder or EmbeddingsGenerator()
    
    def can_handle(self, event: Event) -> bool:
        """Only handle embedding.requested events."""
        return event.event_type == EventType.EMBEDDING_REQUESTED
    
    def process(self, event: Event) -> List[Event]:
        """
        Create embedding for query.
        
        Args:
            event: embedding.requested event
            
        Returns:
            List containing embedding.created event
        """
        
        query = event.data.get("query", "")
        
        if not query:
            print(f"   ERROR: No query to embed")
            return []
        
        # Create embedding
        embedding = self.embedder.generate_embedding(query, input_type="search_query")
        
        print(f"   OK: Embedding created: {self.embedding_dimension}D vector")
        
        # Emit embedding created event
        embedding_created = Event(
            event_type=EventType.EMBEDDING_CREATED,
            data={
                "query": query,
                "embedding": embedding,
                "dimension": self.embedding_dimension,
            },
            correlation_id=event.correlation_id,
        )
        
        return [embedding_created]
    
    def get_transformation_type(self) -> str:
        """Get transformation type."""
        return "query_to_embedding"
