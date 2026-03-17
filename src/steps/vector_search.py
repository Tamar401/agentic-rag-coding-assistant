"""
Step 3: Vector Search
====================
Performs semantic search using embeddings.
"""

from typing import List
import sys
import json
from pathlib import Path

from core.event import Event, EventType
from core.step import TransformationStep


class VectorSearchStep(TransformationStep):
    """
    Step 3: Perform vector search.
    
    Input: embedding.created
    Output: search.completed
    """
    
    def __init__(self, store_file: str = None):
        super().__init__("VectorSearch")
        self.store_file = store_file or "data/vector_store.json"
        self.retriever = None
        
        # Load vector store
        try:
            sys.path.insert(0, str(Path(__file__).parent.parent))
            from retriever import Retriever
            self.retriever = Retriever(self.store_file)
        except Exception as e:
            print(f"   [WARN] Could not load retriever: {e}")
    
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
        
        if not self.retriever:
            print(f"   ERROR: Retriever not available")
            return []
        
        # Perform search
        try:
            results = self.retriever.retrieve(
                embedding,
                top_k=3,
                min_score=0.3
            )
            
            # Process results
            processed = self.retriever.postprocess(results)
            
            confidence = processed.get("confidence", 0.0)
            results_list = processed.get("results", [])
            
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
