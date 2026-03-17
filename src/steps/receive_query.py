"""
Step 1: Receive Query
====================
Entry point - validates user input and initiates workflow.
"""

from typing import List
from core.event import Event, EventType
from core.step import Step


class ReceiveQueryStep(Step):
    """
    Step 1: Receive and validate query from user.
    
    Input: query.received
    Output: embedding.requested
    """
    
    def __init__(self):
        super().__init__("ReceiveQuery")
        self.min_query_length = 3
        self.max_query_length = 500
    
    def can_handle(self, event: Event) -> bool:
        """Only handle query.received events."""
        return event.event_type == EventType.QUERY_RECEIVED
    
    def process(self, event: Event) -> List[Event]:
        """
        Validate query and emit embedding request.
        
        Args:
            event: query.received event
            
        Returns:
            List containing embedding.requested event
        """
        
        query = event.data.get("query", "").strip()
        
        # Validation checks
        if not query:
            return []  # Invalid - don't emit anything
        
        if len(query) < self.min_query_length:
            print(f"   ERROR: Query too short (min: {self.min_query_length})")
            return []
        
        if len(query) > self.max_query_length:
            print(f"   ERROR: Query too long (max: {self.max_query_length})")
            return []
        
        # Validation passed
        print(f"   OK: Query validated: '{query[:50]}...'")
        
        # Emit embedding request
        from core.event import Event, EventType
        embedding_requested = Event(
            event_type=EventType.EMBEDDING_REQUESTED,
            data={"query": query},
            correlation_id=event.correlation_id,
        )
        
        return [embedding_requested]
