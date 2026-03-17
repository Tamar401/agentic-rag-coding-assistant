"""
Step 2: Create Embedding
========================
Converts query string to embedding vector.
"""

from typing import List
import sys
from pathlib import Path

from core.event import Event, EventType
from core.step import TransformationStep


class CreateEmbeddingStep(TransformationStep):
    """
    Step 2: Create embedding for query.
    
    Input: embedding.requested
    Output: embedding.created
    """
    
    def __init__(self):
        super().__init__("CreateEmbedding")
        self.embedding_dimension = 1024
        
        # Try to import real embeddings generator if available
        try:
            sys.path.insert(0, str(Path(__file__).parent.parent))
            from embeddings import EmbeddingsGenerator
            self.embedder = EmbeddingsGenerator()
        except ImportError:
            print("   ⚠️  Real embeddings not available, using mock")
            self.embedder = None
    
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
        if self.embedder:
            embedding = self.embedder.generate_embedding(query)
        else:
            # Mock embedding
            import random
            random.seed(hash(query) % (2**32))
            embedding = [random.gauss(0, 1) for _ in range(self.embedding_dimension)]
            magnitude = sum(x**2 for x in embedding) ** 0.5
            embedding = [x / magnitude for x in embedding]
        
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
