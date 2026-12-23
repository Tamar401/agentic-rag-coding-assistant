"""
Data extraction step for Stage C.

Extracts structured data (Decisions, Rules, Warnings) from documentation
and stores them in the database.
"""

from typing import List, Dict, Any
from datetime import datetime
import re

from src.models.schemas import Decision, Rule, Warning, Severity, Scope, ExtractionResult
from src.database.structured_store import StructuredDataStore


class StructuredDataExtractor:
    """Extracts structured data from text documents"""
    
    def __init__(self, store: StructuredDataStore):
        self.store = store
        self.extraction_history: List[ExtractionResult] = []
    
    def extract_from_text(self, text: str, source: str, confidence_threshold: float = 0.5) -> ExtractionResult:
        """
        Extract structured data from text document.
        
        Args:
            text: Document text to extract from
            source: Source file path
            confidence_threshold: Minimum confidence for inclusion
            
        Returns:
            ExtractionResult with extracted items
        """
        result = ExtractionResult(document_path=source)
        
        try:
            # Extract decisions
            decisions = self._extract_decisions(text, source)
            for decision, confidence in decisions:
                if confidence >= confidence_threshold:
                    result.decisions.append(decision)
                    if self.store.add_decision(decision):
                        result.confidence_score += confidence
            
            # Extract rules
            rules = self._extract_rules(text, source)
            for rule, confidence in rules:
                if confidence >= confidence_threshold:
                    result.rules.append(rule)
                    if self.store.add_rule(rule):
                        result.confidence_score += confidence
            
            # Extract warnings
            warnings = self._extract_warnings(text, source)
            for warning, confidence in warnings:
                if confidence >= confidence_threshold:
                    result.warnings.append(warning)
                    if self.store.add_warning(warning):
                        result.confidence_score += confidence
            
            # Calculate average confidence
            total_items = len(result.decisions) + len(result.rules) + len(result.warnings)
            if total_items > 0:
                result.confidence_score = result.confidence_score / total_items
            
            result.extraction_method = "pattern_matching"
            
        except Exception as e:
            result.errors.append(f"Extraction failed: {str(e)}")
        
        self.extraction_history.append(result)
        return result
    
    def _extract_decisions(self, text: str, source: str) -> List[tuple[Decision, float]]:
        """Extract decision items from text"""
        decisions = []
        
        # Pattern: "Decision: [title]" or "# [Title] (Decision)"
        patterns = [
            r'\b(?:Decision|Decided)\**:\**\s*([^\n]+)',
            r'Decided to\s+([^.\n]+)',
        ]
        
        counter = 1
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                title = match.group(1).strip()
                
                # Extract context around match
                start = max(0, match.start() - 200)
                end = min(len(text), match.end() + 200)
                context = text[start:end]
                
                # The reason is written right after the decision
                following = text[match.end():].split('\n#', 1)[0]
                reason = re.search(r'\b(?:Reason|Rationale)\**:\**\s*([^\n]+)', following)
                
                # Create decision
                decision = Decision(
                    id=f"d-{source.replace('/', '-')}-{counter}",
                    title=title,
                    summary=reason.group(1).strip() if reason else "",
                    tags=self._extract_tags(context),
                    source=source,
                    rationale=context,
                    status="active"
                )
                
                confidence = self._calculate_confidence(title, context)
                decisions.append((decision, confidence))
                counter += 1
        
        return decisions
    
    def _extract_rules(self, text: str, source: str) -> List[tuple[Rule, float]]:
        """Extract rule items from text"""
        rules = []
        
        # Pattern: "Rule: [rule text]" or "Must: [requirement]"
        patterns = [
            r'\b(?:Rule|Guideline)\**:\**\s*([^\n]+)',
            r'(?:MUST|SHOULD|MAY):\s*([^\n.]+)',
            r'Each\s+(\w+)\s+(?:must|should|may)\s+([^\n.]+)',
        ]
        
        counter = 1
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                rule_text = match.group(1).strip()
                
                # Determine enforce level
                enforce_level = "should"
                if "MUST" in match.group(0).upper():
                    enforce_level = "must"
                elif "MAY" in match.group(0).upper():
                    enforce_level = "may"
                
                # Create rule
                rule = Rule(
                    id=f"r-{source.replace('/', '-')}-{counter}",
                    rule_text=rule_text,
                    scope=Scope.GLOBAL,
                    enforce_level=enforce_level,
                    category="general",
                    source=source,
                    status="active"
                )
                
                confidence = self._calculate_confidence(rule_text, text)
                rules.append((rule, confidence))
                counter += 1
        
        # Bullets listed under a heading such as "Rules & Guidelines"
        for rule_text in self._bullets_under_rules(text):
            is_must = re.search(r'\bmust\b|חייב|תמיד', rule_text, re.IGNORECASE)
            rules.append((Rule(
                id=f"r-{source.replace('/', '-')}-{counter}",
                rule_text=rule_text,
                scope=Scope.GLOBAL,
                enforce_level="must" if is_must else "should",
                category="general",
                source=source,
                status="active"
            ), self._calculate_confidence(rule_text, text)))
            counter += 1
        
        return rules
    
    @staticmethod
    def _bullets_under_rules(text: str) -> List[str]:
        """Return the bullets of every section whose heading mentions rules."""
        bullets = []
        rules_level = None
        for line in text.splitlines():
            heading = re.match(r'(#+)\s+(.+)', line)
            if heading:
                level = len(heading.group(1))
                if rules_level is None or level <= rules_level:
                    is_rules = re.search(r'\b(?:rules|guidelines)\b', heading.group(2), re.IGNORECASE)
                    rules_level = level if is_rules else None
            elif rules_level is not None:
                bullet = re.match(r'\s*[-*]\s+(.+)', line)
                if bullet:
                    bullets.append(bullet.group(1).strip())
        return bullets
    
    def _extract_warnings(self, text: str, source: str) -> List[tuple[Warning, float]]:
        """Extract warning items from text"""
        warnings = []
        
        # Pattern: "Warning: [message]" or "⚠️ [warning]" or "Caution: [message]"
        patterns = [
            r'\b(?:Warning|Caution|Alert)\**:\**\s*([^\n]+)',
            r'Be aware:\s*([^\n]+)',
            r'\bNote\**:\**\s*([^\n]+)',
        ]
        
        counter = 1
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                message = match.group(1).strip()
                
                # Use the severity written in the same section, if there is one
                section = text[:match.start()].rsplit('\n#', 1)[-1]
                level = re.search(r'\bSeverity\**:\**\s*(critical|high|medium|low|info)\b', section, re.IGNORECASE)
                severity = Severity(level.group(1).lower()) if level else Severity.MEDIUM
                
                # Create warning
                warning = Warning(
                    id=f"w-{source.replace('/', '-')}-{counter}",
                    area="General",
                    message=message,
                    severity=severity,
                    source=source,
                    status="active"
                )
                
                confidence = self._calculate_confidence(message, text)
                warnings.append((warning, confidence))
                counter += 1
        
        return warnings
    
    def _extract_tags(self, text: str) -> List[str]:
        """Extract tags/keywords from text"""
        # Simple keyword extraction
        keywords = [
            "architecture", "performance", "security", "testing",
            "documentation", "refactoring", "integration", "database",
            "api", "ui", "backend", "frontend", "stage-a", "stage-b", "stage-c"
        ]
        
        tags = []
        for keyword in keywords:
            if keyword.lower() in text.lower():
                tags.append(keyword)
        
        return tags[:5]  # Max 5 tags
    
    def _calculate_confidence(self, item_text: str, context_text: str) -> float:
        """Calculate extraction confidence (0-1)"""
        # Heuristics:
        # - Longer text = higher confidence
        # - More specific keywords = higher confidence
        # - Clear structure = higher confidence
        
        score = 0.3  # The text was found next to an explicit label
        
        # Length heuristic
        if len(item_text) >= 50:
            score += 0.3
        elif len(item_text) >= 20:
            score += 0.2
        else:
            score += 0.1
        
        # Specificity heuristic
        specificity_words = ["specific", "exact", "particular", "defined", "determined"]
        if any(word in item_text.lower() for word in specificity_words):
            score += 0.3
        
        # Structure heuristic
        if item_text.count(".") > 0 or item_text.count(",") > 1:
            score += 0.2
        
        # Context presence
        if len(context_text) > len(item_text) * 2:
            score += 0.2
        
        return min(score, 1.0)  # Cap at 1.0
    
    def get_extraction_stats(self) -> Dict[str, Any]:
        """Get statistics about extraction history"""
        total_decisions = sum(len(r.decisions) for r in self.extraction_history)
        total_rules = sum(len(r.rules) for r in self.extraction_history)
        total_warnings = sum(len(r.warnings) for r in self.extraction_history)
        avg_confidence = (
            sum(r.confidence_score for r in self.extraction_history) / len(self.extraction_history)
            if self.extraction_history else 0.0
        )
        
        return {
            'extractions_performed': len(self.extraction_history),
            'total_decisions_extracted': total_decisions,
            'total_rules_extracted': total_rules,
            'total_warnings_extracted': total_warnings,
            'average_confidence': avg_confidence,
            'total_errors': sum(len(r.errors) for r in self.extraction_history),
        }


# Example usage
if __name__ == "__main__":
    from src.database.structured_store import create_store
    
    # Create store and extractor
    store = create_store("json")
    extractor = StructuredDataExtractor(store)
    
    # Sample document text
    sample_text = """
    # Project Architecture Decision Log
    
    Decision: Use Event-Driven Architecture
    We decided to refactor the MVP into an event-driven system to improve observability
    and testability. This decision impacts how we structure the workflow orchestration.
    
    ## Rules
    
    Rule: Each Step must implement can_handle and process methods
    This is a MUST for polymorphic handling in the workflow.
    
    SHOULD: Document all decisions with rationale and impact analysis
    
    ## Important Notes
    
    Warning: Terminal encoding issues with emoji in Windows PowerShell
    Use ASCII labels instead of emoji characters for terminal output.
    
    Caution: Database queries can be expensive at scale
    Monitor performance and add caching where needed.
    """
    
    # Extract data
    result = extractor.extract_from_text(sample_text, ".kiro/decisions.md")
    
    print(f"Extracted Decisions: {len(result.decisions)}")
    print(f"Extracted Rules: {len(result.rules)}")
    print(f"Extracted Warnings: {len(result.warnings)}")
    print(f"Confidence Score: {result.confidence_score:.2f}")
    print(f"Errors: {result.errors}")
    
    print(f"\nExtraction Stats: {extractor.get_extraction_stats()}")
