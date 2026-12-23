"""
Step 5: Synthesize Answer
==========================
Generates answer using LLM (unless confidence is low).
"""

from typing import List

from core.event import Event, EventType, SynthesisCompletedEvent
from core.step import TransformationStep
from llm import LLMSynthesizer


class SynthesizeStep(TransformationStep):
    """
    Step 5: Generate answer from search results using LLM.
    
    Input: confidence.high OR confidence.medium
    Output: synthesis.completed
    """
    
    def __init__(self, synthesizer: LLMSynthesizer = None):
        super().__init__("Synthesize")
        self.synthesizer = synthesizer or LLMSynthesizer()
    
    def can_handle(self, event: Event) -> bool:
        """Handle high and medium confidence. Low confidence gets no answer."""
        return event.event_type in (EventType.CONFIDENCE_HIGH, EventType.CONFIDENCE_MEDIUM)
    
    def process(self, event: Event) -> List[Event]:
        """
        Generate answer.
        
        Args:
            event: confidence event
            
        Returns:
            List containing synthesis.completed event
        """
        
        confidence = event.data.get("confidence_score", 0.0)
        
        results = event.data.get("results", [])
        
        answer = self.synthesizer.synthesize(event.data.get("query", ""), results)
        sources = [
            {"tool": r["tool"], "file": r["file"], "relevance": r["score"]}
            for r in results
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
