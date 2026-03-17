"""
Database layer for storing extracted structured data.
Stage C: Structured Data Extraction

Provides in-memory and JSON-based storage for Decisions, Rules, and Warnings.
Can be extended with MongoDB or other database backends.
"""

import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from dataclasses import asdict

from src.models.schemas import Decision, Rule, Warning, ExtractionResult


class StructuredDataStore:
    """Base class for structured data storage"""
    
    def add_decision(self, decision: Decision) -> bool:
        """Add a decision to storage"""
        raise NotImplementedError
    
    def add_rule(self, rule: Rule) -> bool:
        """Add a rule to storage"""
        raise NotImplementedError
    
    def add_warning(self, warning: Warning) -> bool:
        """Add a warning to storage"""
        raise NotImplementedError
    
    def get_decisions(self, **filters) -> List[Decision]:
        """Get decisions with optional filters"""
        raise NotImplementedError
    
    def get_rules(self, **filters) -> List[Rule]:
        """Get rules with optional filters"""
        raise NotImplementedError
    
    def get_warnings(self, **filters) -> List[Warning]:
        """Get warnings with optional filters"""
        raise NotImplementedError


class InMemoryStructuredStore(StructuredDataStore):
    """In-memory storage for structured data"""
    
    def __init__(self):
        self.decisions: Dict[str, Decision] = {}
        self.rules: Dict[str, Rule] = {}
        self.warnings: Dict[str, Warning] = {}
    
    def add_decision(self, decision: Decision) -> bool:
        """Add decision to in-memory store"""
        if decision.id in self.decisions:
            return False  # Duplicate ID
        self.decisions[decision.id] = decision
        return True
    
    def add_rule(self, rule: Rule) -> bool:
        """Add rule to in-memory store"""
        if rule.id in self.rules:
            return False  # Duplicate ID
        self.rules[rule.id] = rule
        return True
    
    def add_warning(self, warning: Warning) -> bool:
        """Add warning to in-memory store"""
        if warning.id in self.warnings:
            return False  # Duplicate ID
        self.warnings[warning.id] = warning
        return True
    
    def get_decisions(self, tag: Optional[str] = None, status: Optional[str] = None) -> List[Decision]:
        """Get decisions with optional filters"""
        results = list(self.decisions.values())
        
        if tag:
            results = [d for d in results if tag in d.tags]
        
        if status:
            results = [d for d in results if d.status == status]
        
        return results
    
    def get_rules(self, scope: Optional[str] = None, category: Optional[str] = None, 
                  enforce_level: Optional[str] = None) -> List[Rule]:
        """Get rules with optional filters"""
        results = list(self.rules.values())
        
        if scope:
            results = [r for r in results if r.scope.value == scope]
        
        if category:
            results = [r for r in results if r.category == category]
        
        if enforce_level:
            results = [r for r in results if r.enforce_level == enforce_level]
        
        return results
    
    def get_warnings(self, severity: Optional[str] = None, area: Optional[str] = None,
                     status: Optional[str] = None) -> List[Warning]:
        """Get warnings with optional filters"""
        results = list(self.warnings.values())
        
        if severity:
            results = [w for w in results if w.severity.value == severity]
        
        if area:
            results = [w for w in results if w.area.lower() == area.lower()]
        
        if status:
            results = [w for w in results if w.status == status]
        
        return results
    
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        return {
            'decisions_count': len(self.decisions),
            'rules_count': len(self.rules),
            'warnings_count': len(self.warnings),
            'total_items': len(self.decisions) + len(self.rules) + len(self.warnings),
        }


class JSONStructuredStore(StructuredDataStore):
    """JSON file-based storage for structured data"""
    
    def __init__(self, storage_path: str = "data/structured"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.decisions_file = self.storage_path / "decisions.json"
        self.rules_file = self.storage_path / "rules.json"
        self.warnings_file = self.storage_path / "warnings.json"
        
        # Initialize files if they don't exist
        for file in [self.decisions_file, self.rules_file, self.warnings_file]:
            if not file.exists():
                file.write_text(json.dumps([], indent=2, ensure_ascii=False))
    
    def _load_json(self, file_path: Path) -> List[Dict]:
        """Load JSON from file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return []
    
    def _save_json(self, file_path: Path, data: List[Dict]) -> bool:
        """Save JSON to file"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving {file_path}: {e}")
            return False
    
    def add_decision(self, decision: Decision) -> bool:
        """Add decision to JSON store"""
        decisions = self._load_json(self.decisions_file)
        
        # Check for duplicate ID
        if any(d['id'] == decision.id for d in decisions):
            return False
        
        decisions.append(decision.to_dict())
        return self._save_json(self.decisions_file, decisions)
    
    def add_rule(self, rule: Rule) -> bool:
        """Add rule to JSON store"""
        rules = self._load_json(self.rules_file)
        
        # Check for duplicate ID
        if any(r['id'] == rule.id for r in rules):
            return False
        
        rules.append(rule.to_dict())
        return self._save_json(self.rules_file, rules)
    
    def add_warning(self, warning: Warning) -> bool:
        """Add warning to JSON store"""
        warnings = self._load_json(self.warnings_file)
        
        # Check for duplicate ID
        if any(w['id'] == warning.id for w in warnings):
            return False
        
        warnings.append(warning.to_dict())
        return self._save_json(self.warnings_file, warnings)
    
    def get_decisions(self, tag: Optional[str] = None, status: Optional[str] = None) -> List[Decision]:
        """Get decisions from JSON store"""
        decisions_data = self._load_json(self.decisions_file)
        decisions = [Decision.from_dict(d) for d in decisions_data]
        
        if tag:
            decisions = [d for d in decisions if tag in d.tags]
        
        if status:
            decisions = [d for d in decisions if d.status == status]
        
        return decisions
    
    def get_rules(self, scope: Optional[str] = None, category: Optional[str] = None,
                  enforce_level: Optional[str] = None) -> List[Rule]:
        """Get rules from JSON store"""
        rules_data = self._load_json(self.rules_file)
        rules = [Rule.from_dict(r) for r in rules_data]
        
        if scope:
            rules = [r for r in rules if r.scope.value == scope]
        
        if category:
            rules = [r for r in rules if r.category == category]
        
        if enforce_level:
            rules = [r for r in rules if r.enforce_level == enforce_level]
        
        return rules
    
    def get_warnings(self, severity: Optional[str] = None, area: Optional[str] = None,
                     status: Optional[str] = None) -> List[Warning]:
        """Get warnings from JSON store"""
        warnings_data = self._load_json(self.warnings_file)
        warnings = [Warning.from_dict(w) for w in warnings_data]
        
        if severity:
            warnings = [w for w in warnings if w.severity.value == severity]
        
        if area:
            warnings = [w for w in warnings if w.area.lower() == area.lower()]
        
        if status:
            warnings = [w for w in warnings if w.status == status]
        
        return warnings
    
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        decisions_count = len(self._load_json(self.decisions_file))
        rules_count = len(self._load_json(self.rules_file))
        warnings_count = len(self._load_json(self.warnings_file))
        
        return {
            'decisions_count': decisions_count,
            'rules_count': rules_count,
            'warnings_count': warnings_count,
            'total_items': decisions_count + rules_count + warnings_count,
        }


# Factory function
def create_store(store_type: str = "json") -> StructuredDataStore:
    """Create a structured data store"""
    if store_type == "memory":
        return InMemoryStructuredStore()
    elif store_type == "json":
        return JSONStructuredStore()
    else:
        raise ValueError(f"Unknown store type: {store_type}")


# Example usage
if __name__ == "__main__":
    from src.models.schemas import Severity, Scope
    
    # Create JSON store
    store = create_store("json")
    
    # Add sample data
    decision = Decision(
        id="d-001",
        title="Event-Driven Architecture",
        summary="Use event-driven architecture for Stage B",
        tags=["architecture", "stage-b"],
        source=".kiro/decisions.md"
    )
    
    rule = Rule(
        id="r-001",
        rule_text="Each step must implement can_handle and process methods",
        scope=Scope.CLASS,
        notes="Required for workflow",
        source=".cursor/spec.md",
        category="architecture"
    )
    
    warning = Warning(
        id="w-001",
        area="Encoding",
        message="Emoji characters in Windows PowerShell",
        severity=Severity.MEDIUM,
        source=".claude/README.md",
        resolution="Use ASCII labels"
    )
    
    # Add to store
    store.add_decision(decision)
    store.add_rule(rule)
    store.add_warning(warning)
    
    # Retrieve from store
    decisions = store.get_decisions()
    rules = store.get_rules(category="architecture")
    warnings = store.get_warnings(severity="medium")
    
    print(f"Decisions: {len(decisions)}")
    print(f"Rules (architecture): {len(rules)}")
    print(f"Warnings (medium): {len(warnings)}")
    print(f"Stats: {store.get_stats()}")
