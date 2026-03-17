"""
Core Event Classes
==================
Foundation for event-driven architecture.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from datetime import datetime
from enum import Enum


class EventType(Enum):
    """Enumeration of all event types in the system."""
    
    # Query events
    QUERY_RECEIVED = "query.received"
    EMBEDDING_REQUESTED = "embedding.requested"
    EMBEDDING_CREATED = "embedding.created"
    
    # Search events
    SEARCH_STARTED = "search.started"
    SEARCH_COMPLETED = "search.completed"
    
    # Validation events
    CONFIDENCE_HIGH = "confidence.high"
    CONFIDENCE_LOW = "confidence.low"
    CONFIDENCE_MEDIUM = "confidence.medium"
    
    # Synthesis events
    SYNTHESIS_STARTED = "synthesis.started"
    SYNTHESIS_COMPLETED = "synthesis.completed"
    
    # Answer events
    ANSWER_VALIDATION_PASSED = "answer.validation.passed"
    ANSWER_VALIDATION_FAILED = "answer.validation.failed"
    ANSWER_READY = "answer.ready"
    
    # Error events
    ERROR_OCCURRED = "error.occurred"
    RETRY_NEEDED = "retry.needed"


@dataclass
class Event:
    """
    Base event class.
    
    Represents something that happened in the system.
    Events are immutable and serve as a record of state changes.
    """
    
    event_type: EventType
    timestamp: datetime = field(default_factory=datetime.now)
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None  # Links related events
    
    def __post_init__(self):
        """Validate event after initialization."""
        if not isinstance(self.event_type, EventType):
            raise ValueError(f"Invalid event type: {self.event_type}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "data": self.data,
            "metadata": self.metadata,
            "correlation_id": self.correlation_id,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Event":
        """Create event from dictionary."""
        return cls(
            event_type=EventType(data["type"]),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            data=data.get("data", {}),
            metadata=data.get("metadata", {}),
            correlation_id=data.get("correlation_id"),
        )
    
    def __str__(self) -> str:
        """String representation."""
        return f"Event({self.event_type.value}, {self.timestamp.isoformat()})"


# Specific Event Subclasses (for type hints and clarity)

@dataclass
class QueryReceivedEvent(Event):
    """User submitted a query."""
    
    def __init__(self, query: str, correlation_id: str = None):
        super().__init__(
            event_type=EventType.QUERY_RECEIVED,
            data={"query": query},
            correlation_id=correlation_id,
        )


@dataclass
class EmbeddingCreatedEvent(Event):
    """Embedding vector created for query."""
    
    def __init__(
        self,
        query: str,
        embedding: list,
        dimension: int,
        correlation_id: str = None
    ):
        super().__init__(
            event_type=EventType.EMBEDDING_CREATED,
            data={
                "query": query,
                "embedding": embedding,
                "dimension": dimension,
            },
            correlation_id=correlation_id,
        )


@dataclass
class SearchCompletedEvent(Event):
    """Vector search completed with results."""
    
    def __init__(
        self,
        results: list,
        confidence: float,
        correlation_id: str = None
    ):
        super().__init__(
            event_type=EventType.SEARCH_COMPLETED,
            data={
                "results": results,
                "confidence": confidence,
                "result_count": len(results),
            },
            correlation_id=correlation_id,
        )


@dataclass
class ConfidenceEvent(Event):
    """Confidence level determined."""
    
    def __init__(
        self,
        confidence_level: str,  # "high", "medium", "low"
        confidence_score: float,
        reason: str,
        correlation_id: str = None
    ):
        event_type_map = {
            "high": EventType.CONFIDENCE_HIGH,
            "medium": EventType.CONFIDENCE_MEDIUM,
            "low": EventType.CONFIDENCE_LOW,
        }
        
        super().__init__(
            event_type=event_type_map[confidence_level],
            data={
                "confidence_level": confidence_level,
                "confidence_score": confidence_score,
                "reason": reason,
            },
            correlation_id=correlation_id,
        )


@dataclass
class SynthesisCompletedEvent(Event):
    """LLM synthesis completed."""
    
    def __init__(
        self,
        answer: str,
        confidence: float,
        sources: list,
        correlation_id: str = None
    ):
        super().__init__(
            event_type=EventType.SYNTHESIS_COMPLETED,
            data={
                "answer": answer,
                "confidence": confidence,
                "sources": sources,
                "source_count": len(sources),
            },
            correlation_id=correlation_id,
        )


@dataclass
class AnswerReadyEvent(Event):
    """Answer is ready to be returned to user."""
    
    def __init__(
        self,
        answer: str,
        sources: list,
        confidence: float,
        validation_passed: bool,
        correlation_id: str = None
    ):
        super().__init__(
            event_type=EventType.ANSWER_READY,
            data={
                "answer": answer,
                "sources": sources,
                "confidence": confidence,
                "validation_passed": validation_passed,
            },
            correlation_id=correlation_id,
        )


@dataclass
class ErrorEvent(Event):
    """An error occurred in processing."""
    
    def __init__(
        self,
        error_message: str,
        step: str,
        error_type: str,
        correlation_id: str = None
    ):
        super().__init__(
            event_type=EventType.ERROR_OCCURRED,
            data={
                "error_message": error_message,
                "step": step,
                "error_type": error_type,
            },
            correlation_id=correlation_id,
        )


@dataclass
class RetryNeededEvent(Event):
    """Retry needed due to low confidence or validation failure."""
    
    def __init__(
        self,
        reason: str,
        retry_strategy: str,
        max_retries: int = 3,
        correlation_id: str = None
    ):
        super().__init__(
            event_type=EventType.RETRY_NEEDED,
            data={
                "reason": reason,
                "retry_strategy": retry_strategy,
                "max_retries": max_retries,
            },
            correlation_id=correlation_id,
        )
