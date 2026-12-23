"""
Step 3: Vector Search
====================
Performs semantic search using embeddings.
"""

from typing import List

from core.event import Event, EventType
from core.step import TransformationStep
from embeddings import EmbeddingsGenerator
from notes_index import NotesIndex


class VectorSearchStep(TransformationStep):
    """
    Step 3: Perform vector search.
    
    Input: embedding.created
    Output: search.completed
    """
    
    def __init__(self, embedder: EmbeddingsGenerator = None):
        super().__init__("VectorSearch")
        self.index = NotesIndex(embedder or EmbeddingsGenerator())
    
    def can_handle(self, event: Event) -> bool:
        """Only handle embedding.created events."""
        return event.event_type == EventType.EMBEDDING_CREATED
    
    def process(self, event: Event) -> List[Event]:
        """
        Perform vector search.
        
        Args:
            event: embedding.created event
            
        Returns:
            List containing search.completed event
        """
        
        embedding = event.data.get("embedding", [])
        query = event.data.get("query", "")
        
        if not embedding:
            print(f"   ERROR: No embedding to search")
            return []
        
        # Perform search
        try:
            results_list = self.index.search(embedding, top_k=3)
            confidence = results_list[0]["score"] if results_list else 0.0
            
            print(f"   OK: Search completed: {len(results_list)} results (confidence: {confidence:.2f})")
            
            # Emit search completed event
            search_completed = Event(
                event_type=EventType.SEARCH_COMPLETED,
                data={
                    "query": query,
                    "results": results_list,
                    "confidence": confidence,
                    "result_count": len(results_list),
                },
                correlation_id=event.correlation_id,
            )
            
            return [search_completed]
        
        except Exception as e:
            print(f"   ERROR: Search failed: {e}")
            return []
    
    def get_transformation_type(self) -> str:
        """Get transformation type."""
        return "semantic_search"
