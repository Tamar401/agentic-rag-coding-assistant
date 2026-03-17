"""
Core Module
===========
Event-driven workflow infrastructure.
"""

from .event import (
    Event,
    EventType,
    QueryReceivedEvent,
    EmbeddingCreatedEvent,
    SearchCompletedEvent,
    ConfidenceEvent,
    SynthesisCompletedEvent,
    AnswerReadyEvent,
    ErrorEvent,
    RetryNeededEvent,
)

from .step import (
    Step,
    DecisionStep,
    ValidationStep,
    TransformationStep,
)

from .context import QueryContext

from .workflow import (
    Workflow,
    WorkflowBuilder,
    create_query_context,
)

__all__ = [
    # Events
    "Event",
    "EventType",
    "QueryReceivedEvent",
    "EmbeddingCreatedEvent",
    "SearchCompletedEvent",
    "ConfidenceEvent",
    "SynthesisCompletedEvent",
    "AnswerReadyEvent",
    "ErrorEvent",
    "RetryNeededEvent",
    # Steps
    "Step",
    "DecisionStep",
    "ValidationStep",
    "TransformationStep",
    # Context
    "QueryContext",
    # Workflow
    "Workflow",
    "WorkflowBuilder",
    "create_query_context",
]
