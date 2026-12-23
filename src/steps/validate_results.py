"""
Step 4: Validate Results
========================
Validates search results and determines confidence level.
"""

from typing import List
from core.event import Event, EventType, ConfidenceEvent
from core.step import DecisionStep


class ValidateResultsStep(DecisionStep):
    """
    Step 4: Validate search results.
    
    Input: search.completed
    Output: confidence.high OR confidence.low OR confidence.medium
    """
    
    def __init__(self):
        super().__init__("ValidateResults")
        self.high_threshold = 0.45
        self.low_threshold = 0.15
    
    def can_handle(self, event: Event) -> bool:
        """Only handle search.completed events."""
        return event.event_type == EventType.SEARCH_COMPLETED
    
    def process(self, event: Event) -> List[Event]:
        """
        Validate search results.
        
        Args:
            event: search.completed event
            
        Returns:
            List containing confidence event
        """
        
        results = event.data.get("results", [])
        confidence = event.data.get("confidence", 0.0)
        
        # Validation checks
        checks = {
            "has_results": len(results) > 0,
            "min_confidence": confidence > self.low_threshold,
            "multiple_sources": len(results) > 1 if len(results) > 0 else False,
        }
        
        all_passed = all(checks.values())
        
        # Determine confidence level
        if confidence > self.high_threshold and checks["has_results"]:
            level = "high"
            reason = f"Strong search results (confidence: {confidence:.2f}, {len(results)} sources)"
            print(f"   OK: HIGH confidence")
        elif confidence > self.low_threshold and checks["has_results"]:
            level = "medium"
            reason = f"Moderate search results (confidence: {confidence:.2f})"
            print(f"   WARN: MEDIUM confidence")
        else:
            level = "low"
            reason = f"Weak search results (confidence: {confidence:.2f})"
            print(f"   ERROR: LOW confidence")
        
        # Emit confidence event
        confidence_event = ConfidenceEvent(
            confidence_level=level,
            confidence_score=confidence,
            reason=reason,
            correlation_id=event.correlation_id,
        )
        
        # Pass the search output on, so the answer is based on it.
        confidence_event.data["query"] = event.data.get("query", "")
        confidence_event.data["results"] = results
        
        return [confidence_event]
    
    def get_decision_criteria(self) -> dict:
        """Get decision criteria."""
        return {
            "high_threshold": self.high_threshold,
            "low_threshold": self.low_threshold,
            "criteria": [
                "has_results",
                "min_confidence",
                "multiple_sources",
            ]
        }
