"""
Query analyzer for routing between semantic and structured search.
Stage C: Structured Data Extraction

Analyzes incoming queries to determine which search strategy to use:
- Semantic search: Natural language queries about system concepts
- Structured search: Queries for lists, enumerations, or specific data types
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from enum import Enum
import re


class QueryType(str, Enum):
    """Classification of query types"""
    SEMANTIC = "semantic"           # "How do I install?" "What are the decisions?"
    STRUCTURED = "structured"       # "List all rules" "Get warnings about encoding"
    HYBRID = "hybrid"               # Combination of both
    UNKNOWN = "unknown"


class StructuredDataType(str, Enum):
    """Types of structured data to extract"""
    DECISIONS = "decisions"
    RULES = "rules"
    WARNINGS = "warnings"
    ALL = "all"


@dataclass
class QueryAnalysis:
    """Result of query analysis"""
    query: str
    query_type: QueryType = QueryType.UNKNOWN
    data_types: List[StructuredDataType] = None
    confidence: float = 0.0
    reasoning: str = ""
    filters: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.data_types is None:
            self.data_types = []
        if self.filters is None:
            self.filters = {}


class QueryAnalyzer:
    """Analyzes queries and determines search strategy"""
    
    # Keywords that indicate structured queries
    STRUCTURED_KEYWORDS = {
        'list': ['list', 'show', 'give me', 'list all', 'enumerate', 'all of'],
        'decisions': ['decision', 'decisions', 'architectural', 'chosen'],
        'rules': ['rule', 'rules', 'guideline', 'guidelines', 'standard', 'must'],
        'warnings': ['warning', 'caution', 'alert', 'beware', 'careful'],
        'count': ['how many', 'count', 'total', 'number of'],
        'filter': ['where', 'with', 'from', 'of type', 'severity', 'scope', 'category'],
        'recent': ['recent', 'latest', 'last', 'new'],
    }
    
    # Keywords in Hebrew that indicate structured queries
    STRUCTURED_KEYWORDS_HE = {
        'list': ['רשימה', 'תן לי', 'הצג', 'כל ה'],
        'decisions': ['החלטה', 'החלטות', 'ארכיטקטורה', 'בחירה'],
        'rules': ['כלל', 'כללים', 'הנחיה', 'הנחיות', 'תקן'],
        'warnings': ['התרעה', 'אזהרה', 'זהירות', 'סכנה'],
        'count': ['כמה', 'מספר', 'סה"כ'],
        'filter': ['איפה', 'עם', 'מסוג', 'חומרה', 'טווח'],
    }
    
    def __init__(self):
        self.query_history: List[QueryAnalysis] = []
    
    def analyze(self, query: str) -> QueryAnalysis:
        """
        Analyze query and determine search strategy.
        
        Args:
            query: User's natural language query
            
        Returns:
            QueryAnalysis with type, data types, and filters
        """
        query_lower = query.lower().strip()
        analysis = QueryAnalysis(query=query)
        
        # Check for structured indicators
        structured_score = self._score_structured(query_lower)
        semantic_score = 1.0 - structured_score
        
        # Detect data types
        data_types = self._detect_data_types(query_lower)
        
        # Extract filters
        filters = self._extract_filters(query_lower)
        
        # Determine query type
        if structured_score > 0.7:
            analysis.query_type = QueryType.STRUCTURED
            analysis.confidence = structured_score
        elif semantic_score > 0.7:
            analysis.query_type = QueryType.SEMANTIC
            analysis.confidence = semantic_score
        else:
            analysis.query_type = QueryType.HYBRID
            analysis.confidence = max(structured_score, semantic_score)
        
        analysis.data_types = data_types if data_types else [StructuredDataType.ALL]
        analysis.filters = filters
        analysis.reasoning = self._generate_reasoning(structured_score, semantic_score, data_types)
        
        self.query_history.append(analysis)
        return analysis
    
    def _score_structured(self, query: str) -> float:
        """Score how structured the query is (0-1)"""
        score = 0.0
        weight = 1.0
        total_weight = 0.0
        
        # Check for list/enumerate keywords
        list_keywords = self.STRUCTURED_KEYWORDS['list'] + self.STRUCTURED_KEYWORDS_HE['list']
        if any(kw in query for kw in list_keywords):
            score += 0.4 * weight
        total_weight += 0.4 * weight
        
        # Check for specific data type keywords
        type_keywords = (
            self.STRUCTURED_KEYWORDS['decisions'] +
            self.STRUCTURED_KEYWORDS['rules'] +
            self.STRUCTURED_KEYWORDS['warnings'] +
            self.STRUCTURED_KEYWORDS_HE['decisions'] +
            self.STRUCTURED_KEYWORDS_HE['rules'] +
            self.STRUCTURED_KEYWORDS_HE['warnings']
        )
        if any(kw in query for kw in type_keywords):
            score += 0.3 * weight
        total_weight += 0.3 * weight
        
        # Check for count/aggregate keywords
        count_keywords = self.STRUCTURED_KEYWORDS['count'] + self.STRUCTURED_KEYWORDS_HE['count']
        if any(kw in query for kw in count_keywords):
            score += 0.2 * weight
        total_weight += 0.2 * weight
        
        # Check for filter keywords
        filter_keywords = self.STRUCTURED_KEYWORDS['filter'] + self.STRUCTURED_KEYWORDS_HE['filter']
        if any(kw in query for kw in filter_keywords):
            score += 0.1 * weight
        total_weight += 0.1 * weight
        
        # Normalize
        if total_weight > 0:
            return min(score / total_weight, 1.0)
        return score
    
    def _detect_data_types(self, query: str) -> List[StructuredDataType]:
        """Detect which data types are being queried"""
        types = []
        
        decision_keywords = self.STRUCTURED_KEYWORDS['decisions'] + self.STRUCTURED_KEYWORDS_HE['decisions']
        if any(kw in query for kw in decision_keywords):
            types.append(StructuredDataType.DECISIONS)
        
        rule_keywords = self.STRUCTURED_KEYWORDS['rules'] + self.STRUCTURED_KEYWORDS_HE['rules']
        if any(kw in query for kw in rule_keywords):
            types.append(StructuredDataType.RULES)
        
        warning_keywords = self.STRUCTURED_KEYWORDS['warnings'] + self.STRUCTURED_KEYWORDS_HE['warnings']
        if any(kw in query for kw in warning_keywords):
            types.append(StructuredDataType.WARNINGS)
        
        return types if types else [StructuredDataType.ALL]
    
    def _extract_filters(self, query: str) -> Dict[str, Any]:
        """Extract filter parameters from query"""
        filters = {}
        
        # Extract severity
        severity_match = re.search(r'(critical|high|medium|low|info)', query)
        if severity_match:
            filters['severity'] = severity_match.group(1)
        
        # Extract scope
        scope_match = re.search(r'(global|module|function|class|api)', query)
        if scope_match:
            filters['scope'] = scope_match.group(1)
        
        # Extract tags
        tag_match = re.search(r'(?:tag|tagged|with)\s+(.+?)(?:\s+and|\s+or|$)', query)
        if tag_match:
            filters['tags'] = [t.strip() for t in tag_match.group(1).split(',')]
        
        # Extract status
        status_match = re.search(r'(active|deprecated|resolved|acknowledged|review)', query)
        if status_match:
            filters['status'] = status_match.group(1)
        
        return filters
    
    def _generate_reasoning(self, structured_score: float, semantic_score: float,
                           data_types: List[StructuredDataType]) -> str:
        """Generate explanation for the classification"""
        if structured_score > semantic_score:
            data_type_str = ", ".join([t.value for t in data_types]) if data_types else "unknown"
            return f"Query appears to be structured (score: {structured_score:.2f}). Looking for: {data_type_str}"
        else:
            return f"Query appears to be semantic (score: {semantic_score:.2f}). Natural language understanding needed."
    
    def get_history_stats(self) -> Dict[str, Any]:
        """Get statistics about query analysis history"""
        if not self.query_history:
            return {'total_queries': 0}
        
        type_counts = {}
        for analysis in self.query_history:
            type_counts[analysis.query_type.value] = type_counts.get(analysis.query_type.value, 0) + 1
        
        return {
            'total_queries': len(self.query_history),
            'query_types': type_counts,
            'avg_confidence': sum(a.confidence for a in self.query_history) / len(self.query_history),
        }


# Example usage and testing
if __name__ == "__main__":
    analyzer = QueryAnalyzer()
    
    # Test queries
    test_queries = [
        "How do I install the system?",  # SEMANTIC
        "List all decisions",  # STRUCTURED
        "What are the architectural decisions?",  # Could be either
        "Give me all rules with 'must' enforcement",  # STRUCTURED + FILTERS
        "Show critical warnings",  # STRUCTURED + FILTERS
        "תן לי רשימה של כל ההחלטות",  # STRUCTURED (Hebrew)
        "מה הם כללי הקוד?",  # SEMANTIC (Hebrew)
    ]
    
    for query in test_queries:
        analysis = analyzer.analyze(query)
        print(f"\nQuery: {query}")
        print(f"Type: {analysis.query_type.value}")
        print(f"Data Types: {[t.value for t in analysis.data_types]}")
        print(f"Confidence: {analysis.confidence:.2f}")
        print(f"Filters: {analysis.filters}")
        print(f"Reasoning: {analysis.reasoning}")
    
    print(f"\nHistory Stats: {analyzer.get_history_stats()}")
