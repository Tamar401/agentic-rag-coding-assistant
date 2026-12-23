"""
Workflow Orchestrator
====================
Manages the flow of events through steps.
"""

from typing import List, Dict, Optional, Callable
from .event import Event, EventType
from .step import Step
from .context import QueryContext
import uuid
from datetime import datetime


class Workflow:
    """
    Orchestrates the execution of steps in response to events.
    
    Implements an event-driven loop:
    - Process input event
    - Call appropriate steps
    - Emit output events
    - Repeat until done
    """
    
    def __init__(self, name: str):
        """
        Args:
            name: Unique name for this workflow
        """
        self.name = name
        self.steps: Dict[str, Step] = {}
        self.max_iterations = 100  # Prevent infinite loops
        self.on_complete_callback: Optional[Callable] = None
    
    def register_step(self, step: Step) -> None:
        """
        Register a step.
        
        Args:
            step: Step to register
        """
        if step.name in self.steps:
            raise ValueError(f"Step {step.name} already registered")
        self.steps[step.name] = step
    
    def register_steps(self, steps: List[Step]) -> None:
        """
        Register multiple steps.
        
        Args:
            steps: List of steps to register
        """
        for step in steps:
            self.register_step(step)
    
    def execute(
        self,
        initial_event: Event,
        context: QueryContext
    ) -> QueryContext:
        """
        Execute the workflow starting with an initial event.
        
        Args:
            initial_event: Starting event
            context: Query context to track state
            
        Returns:
            Updated context after workflow execution
        """
        
        # Initialize
        context.add_event(initial_event)
        event_queue: List[Event] = [initial_event]
        iterations = 0
        
        print(f"\n>>> Starting workflow: {self.name}")
        print(f"    Query ID: {context.query_id}")
        print(f"    Initial event: {initial_event.event_type.value}\n")
        
        # Event loop
        while event_queue and iterations < self.max_iterations:
            iterations += 1
            
            # Get next event
            current_event = event_queue.pop(0)
            
            print(f"[{iterations}] Processing: {current_event.event_type.value}")
            
            # Check for terminal events
            if current_event.event_type == EventType.ANSWER_READY:
                context.update_answer(
                    current_event.data["answer"],
                    current_event.data["confidence"],
                    current_event.data["sources"],
                )
                print(f"\n*** Workflow completed!")
                break
            
            if current_event.event_type == EventType.ERROR_OCCURRED:
                print(f"\n!!! Error occurred - stopping workflow")
                context.add_error(current_event.data.get("error_message", "Unknown error"))
                break
            
            # Find steps that can handle this event
            matching_steps = [
                step for step in self.steps.values()
                if step.can_handle(current_event)
            ]
            
            if not matching_steps:
                print(f"    WARNING: No steps can handle {current_event.event_type.value}")
                continue
            
            # Execute each matching step
            for step in matching_steps:
                print(f"    >> Executing: {step.name}")
                
                # Execute step
                emitted_events = step.execute(current_event)
                
                # Track events
                for emitted_event in emitted_events:
                    context.add_event(emitted_event)
                    print(f"       OK: Emitted: {emitted_event.event_type.value}")
                
                # Add emitted events to queue
                event_queue.extend(emitted_events)
        
        if iterations >= self.max_iterations:
            print(f"\nWARNING: Workflow reached max iterations ({self.max_iterations})")
            context.add_error(f"Max iterations reached ({self.max_iterations})")
        
        print(f"\nInfo: Total events: {len(context.events)}")
        print(f"Info: Total iterations: {iterations}")
        
        # Call completion callback
        if self.on_complete_callback:
            self.on_complete_callback(context)
        
        return context
    
    def get_step_names(self) -> List[str]:
        """Get list of registered step names."""
        return list(self.steps.keys())
    
    def get_stats(self) -> Dict[str, any]:
        """Get workflow statistics."""
        return {
            "name": self.name,
            "step_count": len(self.steps),
            "steps": self.get_step_names(),
        }


class WorkflowBuilder:
    """
    Fluent interface for building workflows.
    """
    
    def __init__(self, name: str):
        """
        Args:
            name: Workflow name
        """
        self.workflow = Workflow(name)
    
    def add_step(self, step: Step) -> "WorkflowBuilder":
        """
        Add a step.
        
        Args:
            step: Step to add
            
        Returns:
            Self for chaining
        """
        self.workflow.register_step(step)
        return self
    
    def add_steps(self, steps: List[Step]) -> "WorkflowBuilder":
        """
        Add multiple steps.
        
        Args:
            steps: Steps to add
            
        Returns:
            Self for chaining
        """
        self.workflow.register_steps(steps)
        return self
    
    def on_complete(self, callback: Callable) -> "WorkflowBuilder":
        """
        Set completion callback.
        
        Args:
            callback: Function to call when workflow completes
            
        Returns:
            Self for chaining
        """
        self.workflow.on_complete_callback = callback
        return self
    
    def build(self) -> Workflow:
        """
        Build the workflow.
        
        Returns:
            Configured workflow
        """
        return self.workflow


# Utility function to create a query context
def create_query_context(query: str) -> QueryContext:
    """
    Create a new query context.
    
    Args:
        query: The user's query
        
    Returns:
        New QueryContext
    """
    return QueryContext(
        query=query,
        query_id=str(uuid.uuid4())
    )
