"""
Structured Query Engine for querying extracted data.
Stage C: Structured Data Extraction

Executes structured queries on extracted Decisions, Rules, and Warnings.
Returns formatted results ready for synthesis or direct display.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from src.models.schemas import Decision, Rule, Warning, Severity, Scope
from src.database.structured_store import StructuredDataStore
from src.analyzer.query_analyzer import StructuredDataType


@dataclass
class StructuredQueryResult:
    """Result of executing a structured query"""
    query: str
    data_type: StructuredDataType
    results: List[Dict[str, Any]]
    count: int
    confidence: float = 1.0  # Structured queries have high confidence
    query_time_ms: float = 0.0
    execution_notes: List[str] = None
    
    def __post_init__(self):
        if self.execution_notes is None:
            self.execution_notes = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'query': self.query,
            'data_type': self.data_type.value,
            'count': self.count,
            'results': self.results,
            'confidence': self.confidence,
            'query_time_ms': self.query_time_ms,
            'execution_notes': self.execution_notes,
        }


class StructuredQueryEngine:
    """Engine for executing structured queries on extracted data"""
    
    def __init__(self, store: StructuredDataStore):
        self.store = store
    
    def query_decisions(self, 
                       tag: Optional[str] = None,
                       status: Optional[str] = None,
                       source: Optional[str] = None) -> StructuredQueryResult:
        """
        Query decisions from store.
        
        Args:
            tag: Filter by tag
            status: Filter by status (active, deprecated, superseded)
            source: Filter by source file
            
        Returns:
            StructuredQueryResult with decisions
        """
        start = datetime.now()
        
        decisions = self.store.get_decisions(tag=tag, status=status)
        
        # Apply source filter if provided
        if source:
            decisions = [d for d in decisions if source.lower() in d.source.lower()]
        
        results = []
        for decision in decisions:
            results.append({
                'id': decision.id,
                'title': decision.title,
                'summary': decision.summary,
                'tags': decision.tags,
                'source': decision.source,
                'status': decision.status,
                'observed_at': decision.observed_at.isoformat(),
                'rationale': decision.rationale,
                'impact': decision.impact,
            })
        
        query_time = (datetime.now() - start).total_seconds() * 1000
        
        notes = []
        if tag:
            notes.append(f"Filtered by tag: {tag}")
        if status:
            notes.append(f"Filtered by status: {status}")
        if source:
            notes.append(f"Filtered by source: {source}")
        
        return StructuredQueryResult(
            query=f"decisions(tag={tag}, status={status}, source={source})",
            data_type=StructuredDataType.DECISIONS,
            results=results,
            count=len(results),
            query_time_ms=query_time,
            execution_notes=notes
        )
    
    def query_rules(self,
                   scope: Optional[str] = None,
                   category: Optional[str] = None,
                   enforce_level: Optional[str] = None,
                   source: Optional[str] = None) -> StructuredQueryResult:
        """
        Query rules from store.
        
        Args:
            scope: Filter by scope (global, module, function, class, api)
            category: Filter by category
            enforce_level: Filter by enforce level (must, should, may)
            source: Filter by source file
            
        Returns:
            StructuredQueryResult with rules
        """
        start = datetime.now()
        
        rules = self.store.get_rules(scope=scope, category=category, enforce_level=enforce_level)
        
        # Apply source filter if provided
        if source:
            rules = [r for r in rules if source.lower() in r.source.lower()]
        
        results = []
        for rule in rules:
            results.append({
                'id': rule.id,
                'rule_text': rule.rule_text,
                'scope': rule.scope.value,
                'category': rule.category,
                'enforce_level': rule.enforce_level,
                'source': rule.source,
                'status': rule.status,
                'observed_at': rule.observed_at.isoformat(),
                'notes': rule.notes,
                'examples': rule.examples,
            })
        
        query_time = (datetime.now() - start).total_seconds() * 1000
        
        notes = []
        if scope:
            notes.append(f"Filtered by scope: {scope}")
        if category:
            notes.append(f"Filtered by category: {category}")
        if enforce_level:
            notes.append(f"Filtered by enforcement level: {enforce_level}")
        if source:
            notes.append(f"Filtered by source: {source}")
        
        return StructuredQueryResult(
            query=f"rules(scope={scope}, category={category}, enforce_level={enforce_level})",
            data_type=StructuredDataType.RULES,
            results=results,
            count=len(results),
            query_time_ms=query_time,
            execution_notes=notes
        )
    
    def query_warnings(self,
                      severity: Optional[str] = None,
                      area: Optional[str] = None,
                      status: Optional[str] = None,
                      source: Optional[str] = None) -> StructuredQueryResult:
        """
        Query warnings from store.
        
        Args:
            severity: Filter by severity (critical, high, medium, low, info)
            area: Filter by area
            status: Filter by status (active, resolved, acknowledged)
            source: Filter by source file
            
        Returns:
            StructuredQueryResult with warnings
        """
        start = datetime.now()
        
        warnings = self.store.get_warnings(severity=severity, area=area, status=status)
        
        # Apply source filter if provided
        if source:
            warnings = [w for w in warnings if source.lower() in w.source.lower()]
        
        results = []
        for warning in warnings:
            results.append({
                'id': warning.id,
                'area': warning.area,
                'message': warning.message,
                'severity': warning.severity.value,
                'source': warning.source,
                'status': warning.status,
                'observed_at': warning.observed_at.isoformat(),
                'resolution': warning.resolution,
                'tags': warning.tags,
                'related_decisions': warning.related_decisions,
            })
        
        query_time = (datetime.now() - start).total_seconds() * 1000
        
        notes = []
        if severity:
            notes.append(f"Filtered by severity: {severity}")
        if area:
            notes.append(f"Filtered by area: {area}")
        if status:
            notes.append(f"Filtered by status: {status}")
        if source:
            notes.append(f"Filtered by source: {source}")
        
        return StructuredQueryResult(
            query=f"warnings(severity={severity}, area={area}, status={status})",
            data_type=StructuredDataType.WARNINGS,
            results=results,
            count=len(results),
            query_time_ms=query_time,
            execution_notes=notes
        )
    
    def query_all(self, tag: Optional[str] = None, source: Optional[str] = None) -> Dict[str, StructuredQueryResult]:
        """
        Query all data types.
        
        Args:
            tag: Filter decisions by tag
            source: Filter all by source
            
        Returns:
            Dictionary with results for all data types
        """
        return {
            'decisions': self.query_decisions(tag=tag, source=source),
            'rules': self.query_rules(source=source),
            'warnings': self.query_warnings(source=source),
        }
    
    def format_for_display(self, result: StructuredQueryResult) -> str:
        """Format query result for human display"""
        lines = []
        lines.append(f"Query: {result.query}")
        lines.append(f"Type: {result.data_type.value}")
        lines.append(f"Results: {result.count} items found")
        
        if result.execution_notes:
            lines.append(f"Filters: {', '.join(result.execution_notes)}")
        
        if result.results:
            lines.append("\n" + "=" * 60)
            for i, item in enumerate(result.results, 1):
                lines.append(f"\n[{i}] {result.data_type.value.rstrip('s')}")
                for key, value in item.items():
                    if isinstance(value, list):
                        if value:
                            lines.append(f"  {key}: {', '.join(str(v) for v in value)}")
                    elif isinstance(value, dict):
                        lines.append(f"  {key}: {value}")
                    else:
                        lines.append(f"  {key}: {value}")
        else:
            lines.append("No results found")
        
        return "\n".join(lines)
    
    def format_for_synthesis(self, result: StructuredQueryResult) -> str:
        """Format query result for LLM synthesis"""
        if not result.results:
            return f"No {result.data_type.value} found matching the query."
        
        items_text = []
        for item in result.results:
            if result.data_type == StructuredDataType.DECISIONS:
                reason = f" (reason: {item['summary']})" if item['summary'] else ""
                items_text.append(f"- {item['title']}{reason}")
            elif result.data_type == StructuredDataType.RULES:
                items_text.append(f"- {item['rule_text']} (scope: {item['scope']}, enforce: {item['enforce_level']})")
            elif result.data_type == StructuredDataType.WARNINGS:
                items_text.append(f"- [{item['severity'].upper()}] {item['area']}: {item['message']}")
        
        return "\n".join(items_text)


# Example usage
if __name__ == "__main__":
    from src.database.structured_store import create_store
    from src.models.schemas import Severity, Scope
    
    # Create store and engine
    store = create_store("json")
    engine = StructuredQueryEngine(store)
    
    # Add sample data
    decision = Decision(
        id="d-001",
        title="Event-Driven Architecture",
        summary="Refactored MVP into event-driven system",
        tags=["architecture", "stage-b"],
        source=".kiro/decisions.md"
    )
    
    rule = Rule(
        id="r-001",
        rule_text="Each step must implement can_handle and process",
        scope=Scope.CLASS,
        category="architecture",
        enforce_level="must",
        source=".cursor/spec.md"
    )
    
    warning = Warning(
        id="w-001",
        area="Encoding",
        message="Emoji in PowerShell",
        severity=Severity.MEDIUM,
        source=".claude/README.md"
    )
    
    store.add_decision(decision)
    store.add_rule(rule)
    store.add_warning(warning)
    
    # Query examples
    print("=== Query Decisions ===")
    result = engine.query_decisions(tag="architecture")
    print(engine.format_for_display(result))
    
    print("\n=== Query Rules ===")
    result = engine.query_rules(category="architecture")
    print(engine.format_for_display(result))
    
    print("\n=== Query Warnings ===")
    result = engine.query_warnings(severity="medium")
    print(engine.format_for_display(result))
