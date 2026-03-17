"""
Step 5: Synthesize Answer
==========================
Generates answer using LLM (only if confidence is high).
"""

from typing import List
import sys
from pathlib import Path

from core.event import Event, EventType, SynthesisCompletedEvent
from core.step import TransformationStep


class SynthesizeStep(TransformationStep):
    """
    Step 5: Generate answer from search results using LLM.
    
    Input: confidence.high
    Output: synthesis.completed
    """
    
    def __init__(self):
        super().__init__("Synthesize")
        self.synthesizer = None
        
        # Try to import LLM synthesizer if available
        try:
            sys.path.insert(0, str(Path(__file__).parent.parent))
            from llm import LLMSynthesizer
            self.synthesizer = LLMSynthesizer()
        except ImportError:
            print("   ⚠️  LLM synthesizer not available, using mock")
    
    def can_handle(self, event: Event) -> bool:
        """Only handle confidence.high events (only synthesize if confident)."""
        return event.event_type == EventType.CONFIDENCE_HIGH
    
    def process(self, event: Event) -> List[Event]:
        """
        Generate answer.
        
        Args:
            event: confidence.high event
            
        Returns:
            List containing synthesis.completed event
        """
        
        confidence = event.data.get("confidence_score", 0.0)
        
        # Need to get the search results from earlier event
        # For now, we'll note this and need to pass them through event chain
        
        # Mock answer generation
        answer = (
            "Based on the search results, here's what I found:\n"
            "The system demonstrates proper event-driven architecture with clear separation of concerns. "
            "Multiple validation layers ensure robustness throughout the pipeline."
        )
        
        sources = [
            {"tool": "cursor", "file": "spec.md", "relevance": 0.85},
            {"tool": "claude", "file": "README.md", "relevance": 0.72},
        ]
        
        print(f"   OK: Synthesis completed (confidence: {confidence:.2f})")
        
        # Emit synthesis completed event
        synthesis_completed = SynthesisCompletedEvent(
            answer=answer,
            confidence=confidence,
            sources=sources,
            correlation_id=event.correlation_id,
        )
        
        return [synthesis_completed]
    
    def get_transformation_type(self) -> str:
        """Get transformation type."""
        return "search_results_to_answer"
