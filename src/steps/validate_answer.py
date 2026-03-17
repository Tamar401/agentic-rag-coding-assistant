"""
Step 6: Validate Answer
=======================
Validates the generated answer before returning to user.
"""

from typing import List
from core.event import Event, EventType, AnswerReadyEvent
from core.step import ValidationStep


class ValidateAnswerStep(ValidationStep):
    """
    Step 6: Validate generated answer.
    
    Input: synthesis.completed
    Output: answer.ready OR retry.needed
    """
    
    def __init__(self):
        super().__init__("ValidateAnswer")
        self.min_answer_length = 20
    
    def can_handle(self, event: Event) -> bool:
        """Only handle synthesis.completed events."""
        return event.event_type == EventType.SYNTHESIS_COMPLETED
    
    def process(self, event: Event) -> List[Event]:
        """
        Validate answer.
        
        Args:
            event: synthesis.completed event
            
        Returns:
            List containing answer.ready event
        """
        
        answer = event.data.get("answer", "")
        sources = event.data.get("sources", [])
        confidence = event.data.get("confidence", 0.0)
        
        # Validation checks
        checks = {
            "has_answer": bool(answer),
            "answer_not_empty": len(answer) > self.min_answer_length,
            "has_sources": len(sources) > 0,
            "confidence_valid": 0 <= confidence <= 1,
        }
        
        all_passed = all(checks.values())
        
        if all_passed:
            print(f"   OK: Answer validation PASSED")
            
            # Emit answer ready event
            answer_ready = AnswerReadyEvent(
                answer=answer,
                sources=sources,
                confidence=confidence,
                validation_passed=True,
                correlation_id=event.correlation_id,
            )
            
            return [answer_ready]
        
        else:
            failed_checks = [k for k, v in checks.items() if not v]
            print(f"   ERROR: Answer validation FAILED: {', '.join(failed_checks)}")
            
            # Emit retry event
            from core.event import RetryNeededEvent
            retry = RetryNeededEvent(
                reason=f"Answer validation failed: {', '.join(failed_checks)}",
                retry_strategy="reduce_confidence_threshold",
                correlation_id=event.correlation_id,
            )
            
            return [retry]
    
    def get_validation_rules(self) -> dict:
        """Get validation rules."""
        return {
            "min_answer_length": self.min_answer_length,
            "rules": [
                "has_answer",
                "answer_not_empty",
                "has_sources",
                "confidence_valid",
            ]
        }
