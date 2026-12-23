"""
Stage C - Structured Data Extraction Application

Integrates:
1. Data extraction from documentation
2. Query analysis (semantic vs structured)
3. Structured query engine
4. Semantic search (from Stage B)

Demonstrates hybrid RAG system with both semantic and structured retrieval.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

from src.core.workflow import create_query_context, Workflow, WorkflowBuilder
from src.core.event import Event, EventType, QueryReceivedEvent
from src.analyzer.query_analyzer import QueryAnalyzer, QueryType, StructuredDataType
from src.database.structured_store import create_store
from src.engine.structured_query_engine import StructuredQueryEngine
from src.extraction.extractor import StructuredDataExtractor
from src.app_v2_event_driven import create_rag_workflow, process_query as run_semantic_query


PROJECT_ROOT = Path(__file__).resolve().parent.parent
NO_ANSWER = "No relevant information was found in the project notes."


class HybridRAGApp:
    """
    Hybrid RAG application combining semantic and structured retrieval.
    
    Stages:
    - Stage A (MVP): Semantic search with embeddings
    - Stage B (Event-Driven): Event-based orchestration
    - Stage C (Hybrid): Structured data extraction + routing
    """
    
    def __init__(self, store_type: str = "memory"):
        """Initialize hybrid RAG application"""
        # Initialize components
        self.query_analyzer = QueryAnalyzer()
        self.structured_store = create_store(store_type)
        self.structured_engine = StructuredQueryEngine(self.structured_store)
        self.extractor = StructuredDataExtractor(self.structured_store)
        
        # Initialize semantic search workflow (from Stage B)
        self.semantic_workflow = create_rag_workflow()
        
        # Statistics
        self.query_count = 0
        self.semantic_queries = 0
        self.structured_queries = 0
        self.hybrid_queries = 0
    
    def initialize_data(self):
        """Extract structured data from documentation files"""
        print("Initializing structured data extraction...")
        
        doc_dirs = [".cursor", ".claude", ".kiro"]
        
        for doc_dir in doc_dirs:
            doc_path = PROJECT_ROOT / doc_dir
            if not doc_path.exists():
                print(f"  Skipping {doc_dir} (not found)")
                continue
            
            # Find markdown files
            md_files = sorted(doc_path.glob("*.md"))
            for md_file in md_files:
                try:
                    text = md_file.read_text(encoding='utf-8')
                    result = self.extractor.extract_from_text(text, f"{doc_dir}/{md_file.name}")
                    print(f"  {md_file}: {len(result.decisions)} decisions, "
                          f"{len(result.rules)} rules, {len(result.warnings)} warnings")
                except Exception as e:
                    print(f"  Error processing {md_file}: {e}")
        
        print(f"Extraction complete. Stats: {self.extractor.get_extraction_stats()}\n")
    
    def process_query(self, query: str) -> Dict[str, Any]:
        """
        Process query using hybrid approach.
        
        1. Analyze query type (semantic, structured, hybrid)
        2. Route to appropriate engine(s)
        3. Merge results
        """
        self.query_count += 1
        query_id = f"query-{self.query_count}"
        
        print(f"\n{'='*70}")
        print(f"Query #{self.query_count}: {query}")
        print(f"{'='*70}")
        
        # Step 1: Analyze query
        analysis = self.query_analyzer.analyze(query)
        print(f"[Analysis] Type: {analysis.query_type.value}, Confidence: {analysis.confidence:.2f}")
        print(f"           Reasoning: {analysis.reasoning}")
        
        result = {
            'query_id': query_id,
            'query': query,
            'analysis': {
                'type': analysis.query_type.value,
                'confidence': analysis.confidence,
                'data_types': [t.value for t in analysis.data_types],
                'filters': analysis.filters,
            },
            'semantic_results': None,
            'sources': [],
            'structured_results': None,
            'final_answer': None,
            'execution_time_ms': 0,
        }
        
        start_time = datetime.now()
        
        # Step 2: Route query
        if analysis.query_type == QueryType.STRUCTURED:
            print(f"[Routing] -> Structured Query Engine")
            self.structured_queries += 1
            result['structured_results'] = self._execute_structured_query(analysis)
            result['final_answer'] = self._format_structured_response(result['structured_results'])
        
        elif analysis.query_type == QueryType.SEMANTIC:
            print(f"[Routing] -> Semantic Search (Stage B)")
            self.semantic_queries += 1
            result['semantic_results'], result['sources'] = self._execute_semantic_query(query)
            result['final_answer'] = result['semantic_results']
        
        else:  # HYBRID
            print(f"[Routing] -> Hybrid (both engines)")
            self.hybrid_queries += 1
            result['semantic_results'], result['sources'] = self._execute_semantic_query(query)
            result['structured_results'] = self._execute_structured_query(analysis)
            result['final_answer'] = self._merge_results(
                result['semantic_results'],
                result['structured_results']
            )
        
        result['execution_time_ms'] = (datetime.now() - start_time).total_seconds() * 1000
        
        print(f"\n[Result] Answer: {result['final_answer'][:100]}..." 
              if len(result['final_answer']) > 100 else f"\n[Result] Answer: {result['final_answer']}")
        print(f"[Timing] Execution time: {result['execution_time_ms']:.2f}ms\n")
        
        return result
    
    def _execute_semantic_query(self, query: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Run the Stage B workflow and return the answer and its sources"""
        result = run_semantic_query(query, self.semantic_workflow)
        if not result["answer"]:
            return NO_ANSWER, []
        return result["answer"], result["sources"]
    
    def _execute_structured_query(self, analysis) -> Dict[str, Any]:
        """Execute structured query based on analysis"""
        results = {}
        
        # Filter only valid filter keys for each data type
        valid_decision_filters = {'tag', 'status', 'source'}
        valid_rule_filters = {'scope', 'category', 'enforce_level', 'source'}
        valid_warning_filters = {'severity', 'area', 'status', 'source'}
        
        data_types = analysis.data_types
        if StructuredDataType.ALL in data_types:
            data_types = [
                StructuredDataType.DECISIONS,
                StructuredDataType.RULES,
                StructuredDataType.WARNINGS,
            ]
        
        for data_type in data_types:
            if data_type == StructuredDataType.DECISIONS:
                filters = {k: v for k, v in analysis.filters.items() if k in valid_decision_filters}
                query_result = self.structured_engine.query_decisions(**filters)
                results['decisions'] = query_result
                print(f"  - Found {query_result.count} decisions")
            
            elif data_type == StructuredDataType.RULES:
                filters = {k: v for k, v in analysis.filters.items() if k in valid_rule_filters}
                query_result = self.structured_engine.query_rules(**filters)
                results['rules'] = query_result
                print(f"  - Found {query_result.count} rules")
            
            elif data_type == StructuredDataType.WARNINGS:
                filters = {k: v for k, v in analysis.filters.items() if k in valid_warning_filters}
                query_result = self.structured_engine.query_warnings(**filters)
                results['warnings'] = query_result
                print(f"  - Found {query_result.count} warnings")
        
        return results
    
    def _format_structured_response(self, structured_results: Dict[str, Any]) -> str:
        """Format structured query results for display"""
        if not structured_results:
            return "No structured data found for this query."
        
        lines = []
        for data_type, query_result in structured_results.items():
            if query_result.count > 0:
                formatted = self.structured_engine.format_for_synthesis(query_result)
                lines.append(f"\n{data_type.upper()}:\n{formatted}")
        
        return "\n".join(lines) if lines else "No results found."
    
    def _merge_results(self, semantic: str, structured: Dict[str, Any]) -> str:
        """Merge semantic and structured results"""
        parts = []
        if semantic != NO_ANSWER:
            parts.append(f"From the notes:\n{semantic}")
        if any(query_result.count for query_result in structured.values()):
            parts.append(self._format_structured_response(structured).strip())
        return "\n\n".join(parts) if parts else NO_ANSWER
    
    def get_stats(self) -> Dict[str, Any]:
        """Get application statistics"""
        return {
            'total_queries': self.query_count,
            'semantic_queries': self.semantic_queries,
            'structured_queries': self.structured_queries,
            'hybrid_queries': self.hybrid_queries,
            'extraction_stats': self.extractor.get_extraction_stats(),
            'analyzer_stats': self.query_analyzer.get_history_stats(),
            'store_stats': self.structured_store.get_stats(),
        }


def main():
    """Main entry point for Stage C demonstration"""
    print("\n" + "="*70)
    print("STAGE C - STRUCTURED DATA EXTRACTION")
    print("Hybrid RAG System: Semantic + Structured Retrieval")
    print("="*70 + "\n")
    
    # Initialize app
    app = HybridRAGApp()
    
    # Extract structured data
    app.initialize_data()
    
    # Test queries covering different types
    test_queries = [
        # Semantic queries
        "How should I use the event-driven architecture?",
        "What are the key components of the system?",
        
        # Structured queries  
        "List all decisions",
        "Show me all rules with 'must' enforcement",
        "Give me warnings about encoding",
        "תן לי רשימה של כל ההחלטות",  # Hebrew: List all decisions
        
        # Hybrid queries
        "What decisions were made about architecture and how do I implement them?",
    ]
    
    # Process queries
    results = []
    for query in test_queries:
        result = app.process_query(query)
        results.append(result)
    
    # Print final statistics
    print("\n" + "="*70)
    print("FINAL STATISTICS")
    print("="*70)
    stats = app.get_stats()
    print(f"Total Queries: {stats['total_queries']}")
    print(f"  - Semantic: {stats['semantic_queries']}")
    print(f"  - Structured: {stats['structured_queries']}")
    print(f"  - Hybrid: {stats['hybrid_queries']}")
    print(f"\nExtraction Stats:")
    for key, value in stats['extraction_stats'].items():
        print(f"  {key}: {value}")
    print(f"\nStructured Store Stats:")
    for key, value in stats['store_stats'].items():
        print(f"  {key}: {value}")
    
    return results


if __name__ == "__main__":
    main()
