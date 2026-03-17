"""
Core Step Classes
=================
Base classes for workflow steps.
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from .event import Event, EventType


class Step(ABC):
    """
    Base class for all workflow steps.
    
    Each step:
    - Receives events as input
    - Processes them
    - Emits one or more events as output
    - Can validate inputs and make decisions
    """
    
    def __init__(self, name: str):
        """
        Args:
            name: Unique name for this step
        """
        self.name = name
        self.enabled = True
    
    @abstractmethod
    def can_handle(self, event: Event) -> bool:
        """
        Check if this step can handle the given event.
        
        Args:
            event: Event to check
            
        Returns:
            True if this step should process this event
        """
        pass
    
    @abstractmethod
    def process(self, event: Event) -> List[Event]:
        """
        Process an event and emit zero or more new events.
        
        Args:
            event: Input event to process
            
        Returns:
            List of emitted events (can be empty)
        """
        pass
    
    def validate_input(self, event: Event) -> tuple[bool, Optional[str]]:
        """
        Validate input event.
        
        Args:
            event: Event to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if event is None:
            return False, "Event is None"
        if not isinstance(event, Event):
            return False, "Event is not an Event instance"
        return True, None
    
    def execute(self, event: Event) -> List[Event]:
        """
        Execute the step with error handling.
        
        Args:
            event: Input event
            
        Returns:
            List of emitted events
        """
        if not self.enabled:
            return []
        
        # Validate input
        is_valid, error_msg = self.validate_input(event)
        if not is_valid:
            from .event import ErrorEvent
            return [ErrorEvent(error_msg, self.name, "validation_error", event.correlation_id)]
        
        # Check if this step can handle the event
        if not self.can_handle(event):
            return []
        
        # Process
        try:
            events = self.process(event)
            # Preserve correlation ID
            for emitted_event in events:
                if emitted_event.correlation_id is None:
                    emitted_event.correlation_id = event.correlation_id
            return events
        
        except Exception as e:
            from .event import ErrorEvent
            return [
                ErrorEvent(
                    str(e),
                    self.name,
                    type(e).__name__,
                    event.correlation_id
                )
            ]
    
    def __str__(self) -> str:
        return f"Step({self.name})"


class DecisionStep(Step):
    """
    A step that makes a decision and routes to different outcomes.
    """
    
    @abstractmethod
    def get_decision_criteria(self) -> dict:
        """
        Get the criteria used for decision making.
        
        Returns:
            Dictionary describing the criteria
        """
        pass


class ValidationStep(Step):
    """
    A step that validates data and emits pass/fail events.
    """
    
    @abstractmethod
    def get_validation_rules(self) -> dict:
        """
        Get the validation rules.
        
        Returns:
            Dictionary describing the rules
        """
        pass


class TransformationStep(Step):
    """
    A step that transforms data.
    """
    
    @abstractmethod
    def get_transformation_type(self) -> str:
        """
        Get the type of transformation.
        
        Returns:
            String describing the transformation
        """
        pass
