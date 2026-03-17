"""
Data models for structured extraction in RAG system.
Stage C: Structured Data Extraction

Defines schemas for Decisions, Rules, and Warnings that will be extracted
from documentation and stored in database.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class Severity(str, Enum):
    """Warning severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Scope(str, Enum):
    """Rule scope definitions"""
    GLOBAL = "global"
    MODULE = "module"
    FUNCTION = "function"
    CLASS = "class"
    API = "api"


@dataclass
class Decision:
    """
    Represents an architectural or technical decision.
    
    Example:
        Decision(
            id="d-001",
            title="Use Event-Driven Architecture",
            summary="Decided to refactor MVP into event-driven system for observability",
            tags=["architecture", "refactoring", "stage-b"],
            source=".kiro/decisions.md",
            observed_at=datetime(2026, 3, 12)
        )
    """
    id: str
    title: str
    summary: str
    tags: List[str] = field(default_factory=list)
    source: str = ""
    observed_at: datetime = field(default_factory=datetime.now)
    
    # Optional fields
    rationale: Optional[str] = None
    alternatives: List[str] = field(default_factory=list)
    impact: Optional[str] = None
    status: str = "active"  # active, deprecated, superseded
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, handling datetime serialization"""
        data = asdict(self)
        data['observed_at'] = self.observed_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Decision':
        """Create from dictionary, handling datetime deserialization"""
        data_copy = data.copy()
        if isinstance(data_copy.get('observed_at'), str):
            data_copy['observed_at'] = datetime.fromisoformat(data_copy['observed_at'])
        return cls(**data_copy)


@dataclass
class Rule:
    """
    Represents a coding or architectural rule.
    
    Example:
        Rule(
            id="r-001",
            rule_text="Each step must implement can_handle() and process() methods",
            scope=Scope.CLASS,
            notes="Required for polymorphic step handling in workflow",
            source=".cursor/spec.md",
            observed_at=datetime(2026, 3, 12)
        )
    """
    id: str
    rule_text: str
    scope: Scope = Scope.GLOBAL
    notes: str = ""
    source: str = ""
    observed_at: datetime = field(default_factory=datetime.now)
    
    # Optional fields
    category: str = "general"  # architecture, testing, documentation, performance, security
    enforce_level: str = "must"  # must, should, may
    examples: List[str] = field(default_factory=list)
    status: str = "active"  # active, deprecated, review
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, handling datetime and enum serialization"""
        data = asdict(self)
        data['scope'] = self.scope.value
        data['observed_at'] = self.observed_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Rule':
        """Create from dictionary, handling datetime and enum deserialization"""
        data_copy = data.copy()
        if isinstance(data_copy.get('scope'), str):
            data_copy['scope'] = Scope(data_copy['scope'])
        if isinstance(data_copy.get('observed_at'), str):
            data_copy['observed_at'] = datetime.fromisoformat(data_copy['observed_at'])
        return cls(**data_copy)


@dataclass
class Warning:
    """
    Represents an important warning or caution.
    
    Example:
        Warning(
            id="w-001",
            area="Encoding",
            message="Terminal encoding issues with emoji characters in Windows PowerShell",
            severity=Severity.MEDIUM,
            source=".claude/README.md",
            observed_at=datetime(2026, 3, 12)
        )
    """
    id: str
    area: str
    message: str
    severity: Severity = Severity.MEDIUM
    source: str = ""
    observed_at: datetime = field(default_factory=datetime.now)
    
    # Optional fields
    resolution: Optional[str] = None
    status: str = "active"  # active, resolved, acknowledged
    tags: List[str] = field(default_factory=list)
    related_decisions: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, handling datetime and enum serialization"""
        data = asdict(self)
        data['severity'] = self.severity.value
        data['observed_at'] = self.observed_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Warning':
        """Create from dictionary, handling datetime and enum deserialization"""
        data_copy = data.copy()
        if isinstance(data_copy.get('severity'), str):
            data_copy['severity'] = Severity(data_copy['severity'])
        if isinstance(data_copy.get('observed_at'), str):
            data_copy['observed_at'] = datetime.fromisoformat(data_copy['observed_at'])
        return cls(**data_copy)


@dataclass
class ExtractionResult:
    """
    Result of structured data extraction from a document.
    """
    document_path: str
    extracted_at: datetime = field(default_factory=datetime.now)
    decisions: List[Decision] = field(default_factory=list)
    rules: List[Rule] = field(default_factory=list)
    warnings: List[Warning] = field(default_factory=list)
    
    # Metadata
    confidence_score: float = 0.0  # 0-1, how confident is extraction
    extraction_method: str = "llm"  # llm, pattern-matching, hybrid
    errors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'document_path': self.document_path,
            'extracted_at': self.extracted_at.isoformat(),
            'decisions': [d.to_dict() for d in self.decisions],
            'rules': [r.to_dict() for r in self.rules],
            'warnings': [w.to_dict() for w in self.warnings],
            'confidence_score': self.confidence_score,
            'extraction_method': self.extraction_method,
            'errors': self.errors,
        }


# Validation helpers
def validate_decision(decision: Decision) -> tuple[bool, str]:
    """Validate decision has required fields"""
    if not decision.id or not decision.title:
        return False, "Decision must have id and title"
    if not decision.summary or len(decision.summary) < 10:
        return False, "Decision summary must be at least 10 characters"
    return True, "OK"


def validate_rule(rule: Rule) -> tuple[bool, str]:
    """Validate rule has required fields"""
    if not rule.id or not rule.rule_text:
        return False, "Rule must have id and rule_text"
    if len(rule.rule_text) < 10:
        return False, "Rule text must be at least 10 characters"
    if rule.enforce_level not in ["must", "should", "may"]:
        return False, f"Invalid enforce_level: {rule.enforce_level}"
    return True, "OK"


def validate_warning(warning: Warning) -> tuple[bool, str]:
    """Validate warning has required fields"""
    if not warning.id or not warning.area or not warning.message:
        return False, "Warning must have id, area, and message"
    if len(warning.message) < 10:
        return False, "Warning message must be at least 10 characters"
    return True, "OK"


# Example usage
if __name__ == "__main__":
    # Create examples
    decision = Decision(
        id="d-001",
        title="Event-Driven Architecture",
        summary="Refactored MVP into event-driven system for better observability and testability",
        tags=["architecture", "stage-b", "refactoring"],
        source=".kiro/decisions.md",
        rationale="Events provide audit trail and enable better debugging",
        impact="Enables Stage C structured extraction routing"
    )
    
    rule = Rule(
        id="r-001",
        rule_text="Each Step class must implement can_handle() and process() methods",
        scope=Scope.CLASS,
        notes="Required for polymorphic step handling in workflow orchestration",
        source=".cursor/spec.md",
        category="architecture",
        enforce_level="must",
        examples=[
            "class ReceiveQueryStep(Step): def can_handle(event: Event) -> bool: ...",
            "class VectorSearchStep(Step): def process(event: Event) -> Event: ..."
        ]
    )
    
    warning = Warning(
        id="w-001",
        area="Terminal Encoding",
        message="Emoji characters cause UnicodeEncodeError in Windows PowerShell",
        severity=Severity.MEDIUM,
        source=".claude/README.md",
        resolution="Use ASCII-compatible labels instead of emoji",
        tags=["windows", "encoding", "ui"],
        related_decisions=["d-001"]  # Related to Stage B event-driven decision
    )
    
    # Test serialization
    print("Decision:", decision.to_dict())
    print("\nRule:", rule.to_dict())
    print("\nWarning:", warning.to_dict())
    
    # Test validation
    is_valid, msg = validate_decision(decision)
    print(f"\nDecision valid: {is_valid} - {msg}")
    
    is_valid, msg = validate_rule(rule)
    print(f"Rule valid: {is_valid} - {msg}")
    
    is_valid, msg = validate_warning(warning)
    print(f"Warning valid: {is_valid} - {msg}")
