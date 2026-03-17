"""
Query Context
=============
Holds state for a single query's workflow.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime
from .event import Event


@dataclass
class QueryContext:
    """
    Holds all state related to a single query being processed.
    
    Immutable across most operations - use update_* methods to change state.
    """
    
    # Input
    query: str
    query_id: str
    
    # Processing
    query_embedding: Optional[List[float]] = None
    embedding_dimension: Optional[int] = None
    
    # Search results
    search_results: List[Dict[str, Any]] = field(default_factory=list)
    retrieved_confidence: float = 0.0
    
    # Answer
    answer: Optional[str] = None
    answer_confidence: float = 0.0
    sources: List[Dict[str, Any]] = field(default_factory=list)
    
    # Status
    status: str = "initialized"  # initialized → embedding → searching → synthesizing → done
    retry_count: int = 0
    max_retries: int = 3
    
    # Tracking
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    events: List[Event] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    
    def add_event(self, event: Event) -> None:
        """Record an event."""
        self.events.append(event)
        self.updated_at = datetime.now()
    
    def add_error(self, error: str) -> None:
        """Record an error."""
        self.errors.append(error)
        self.updated_at = datetime.now()
    
    def update_status(self, new_status: str) -> None:
        """Update processing status."""
        self.status = new_status
        self.updated_at = datetime.now()
    
    def update_embedding(self, embedding: List[float], dimension: int) -> None:
        """Update embedding."""
        self.query_embedding = embedding
        self.embedding_dimension = dimension
        self.update_status("embedded")
    
    def update_search_results(
        self,
        results: List[Dict[str, Any]],
        confidence: float
    ) -> None:
        """Update search results."""
        self.search_results = results
        self.retrieved_confidence = confidence
        self.update_status("searched")
    
    def update_answer(
        self,
        answer: str,
        confidence: float,
        sources: List[Dict[str, Any]]
    ) -> None:
        """Update answer."""
        self.answer = answer
        self.answer_confidence = confidence
        self.sources = sources
        self.update_status("answered")
    
    def increment_retry(self) -> None:
        """Increment retry counter."""
        self.retry_count += 1
        self.updated_at = datetime.now()
    
    def can_retry(self) -> bool:
        """Check if we can still retry."""
        return self.retry_count < self.max_retries
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the context."""
        return {
            "query_id": self.query_id,
            "query": self.query,
            "status": self.status,
            "search_results_count": len(self.search_results),
            "retrieved_confidence": round(self.retrieved_confidence, 4),
            "answer": self.answer[:100] if self.answer else None,
            "answer_confidence": round(self.answer_confidence, 4),
            "sources_count": len(self.sources),
            "retry_count": self.retry_count,
            "event_count": len(self.events),
            "error_count": len(self.errors),
            "processing_time_seconds": (self.updated_at - self.created_at).total_seconds(),
        }
    
    def get_event_history(self) -> List[str]:
        """Get event history as strings."""
        return [f"{e.timestamp.strftime('%H:%M:%S')} - {e.event_type.value}" for e in self.events]
    
    def __str__(self) -> str:
        return f"QueryContext(id={self.query_id}, status={self.status}, events={len(self.events)})"
