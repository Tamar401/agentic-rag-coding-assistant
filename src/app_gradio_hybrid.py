"""
Hybrid RAG Web Interface with Gradio
Stage C: Interactive hybrid semantic + structured querying

Combines all three stages into a single web interface:
- Stage A: Semantic search with embeddings
- Stage B: Event-driven processing
- Stage C: Query analysis + structured/semantic routing
"""

import gradio as gr
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime
from typing import List, Dict, Any, Tuple

from src.app_v3_hybrid import HybridRAGApp
from src.analyzer.query_analyzer import QueryType


# Global app instance
app = None
query_history = []


def initialize_app():
    """Initialize the hybrid RAG app"""
    global app
    if app is None:
        app = HybridRAGApp()
        app.initialize_data()
    return app


def format_result(result: Dict[str, Any]) -> str:
    """Format query result for display"""
    lines = []
    
    # Query info
    lines.append(f"🔍 Query: {result['query']}")
    lines.append(f"📊 Type: {result['analysis']['type'].upper()}")
    lines.append(f"📈 Confidence: {result['analysis']['confidence']:.2%}")
    lines.append("")
    
    # Timing
    lines.append(f"⏱️  Execution Time: {result['execution_time_ms']:.2f}ms")
    lines.append("")
    
    # Answer
    lines.append("=" * 60)
    lines.append("📝 Answer:")
    lines.append("=" * 60)
    lines.append(result['final_answer'])
    lines.append("=" * 60)
    
    return "\n".join(lines)


def process_hybrid_query(query: str) -> Tuple[str, str, str]:
    """
    Process a query through hybrid RAG system.
    
    Returns:
        (answer, metadata, history)
    """
    global app, query_history
    
    if not query.strip():
        return "⚠️ Please enter a query", "", "\n".join(query_history[-5:]) if query_history else "No history yet"
    
    # Initialize app if needed
    if app is None:
        initialize_app()
    
    try:
        # Process query
        result = app.process_query(query)
        
        # Format result
        answer_text = format_result(result)
        
        # Create metadata display
        metadata_lines = [
            f"Query ID: {result['query_id']}",
            f"Analysis Type: {result['analysis']['type']}",
            f"Confidence: {result['analysis']['confidence']:.2%}",
            f"Data Types: {', '.join(result['analysis']['data_types'])}",
            f"Execution Time: {result['execution_time_ms']:.2f}ms",
        ]
        
        if result['analysis']['filters']:
            metadata_lines.append(f"Filters: {result['analysis']['filters']}")
        
        metadata_text = "\n".join(metadata_lines)
        
        # Add to history
        timestamp = datetime.now().strftime("%H:%M:%S")
        history_entry = f"[{timestamp}] ({result['analysis']['type']}) {query}"
        query_history.append(history_entry)
        
        history_text = "\n".join(query_history[-10:])  # Last 10 queries
        
        return answer_text, metadata_text, history_text
        
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}"
        return error_msg, f"Error Type: {type(e).__name__}", "\n".join(query_history[-5:])


def get_system_stats() -> str:
    """Get system statistics"""
    global app
    
    if app is None:
        initialize_app()
    
    stats = app.get_stats()
    
    lines = [
        "📊 System Statistics",
        "=" * 40,
        f"Total Queries Processed: {stats['total_queries']}",
        f"  - Semantic: {stats['semantic_queries']}",
        f"  - Structured: {stats['structured_queries']}",
        f"  - Hybrid: {stats['hybrid_queries']}",
        "",
        "📚 Extraction Statistics:",
        f"  - Decisions: {stats['extraction_stats']['total_decisions_extracted']}",
        f"  - Rules: {stats['extraction_stats']['total_rules_extracted']}",
        f"  - Warnings: {stats['extraction_stats']['total_warnings_extracted']}",
        "",
        "💾 Data Store:",
        f"  - Decisions: {stats['store_stats']['decisions_count']}",
        f"  - Rules: {stats['store_stats']['rules_count']}",
        f"  - Warnings: {stats['store_stats']['warnings_count']}",
    ]
    
    return "\n".join(lines)


def get_example_queries() -> str:
    """Get example queries for each type"""
    examples = {
        "🔍 Semantic Queries": [
            "How do I use the event-driven architecture?",
            "What are the key components of the system?",
            "How do I get started with embeddings?",
        ],
        "📋 Structured Queries": [
            "List all decisions",
            "Show me all rules with 'must' enforcement",
            "Give me warnings about encoding",
            "תן לי רשימה של כל ההחלטות",
        ],
        "🔄 Hybrid Queries": [
            "What decisions were made and how do I implement them?",
            "Show all rules and explain the architecture",
        ],
    }
    
    lines = []
    for category, queries in examples.items():
        lines.append(f"\n{category}")
        lines.append("-" * 40)
        for i, q in enumerate(queries, 1):
            lines.append(f"{i}. {q}")
    
    return "\n".join(lines)


def create_gradio_interface():
    """Create Gradio interface for Hybrid RAG"""
    
    with gr.Blocks(title="Hybrid RAG System - All Stages", theme=gr.themes.Soft(primary_hue="purple")) as interface:
        
        # Header
        gr.Markdown("""
        # 🚀 Hybrid RAG System
        **Combining Semantic Search + Structured Queries**
        
        - **Stage A**: Semantic search with embeddings (MVP)
        - **Stage B**: Event-driven architecture (observable)
        - **Stage C**: Hybrid intelligence (this interface!)
        """)
        
        with gr.Row():
            with gr.Column(scale=2):
                gr.Markdown("## 🔍 Query Interface")
                
                # Query input
                query_input = gr.Textbox(
                    label="Enter Your Query",
                    placeholder="Ask a semantic question or request structured data...",
                    lines=2,
                    interactive=True
                )
                
                with gr.Row():
                    submit_btn = gr.Button("🚀 Process Query", variant="primary", size="lg")
                    clear_btn = gr.Button("🗑️ Clear", size="lg")
                
                # Examples
                with gr.Accordion("📚 Example Queries", open=False):
                    examples_display = gr.Markdown(get_example_queries())
        
            with gr.Column(scale=1):
                gr.Markdown("## 📊 Quick Stats")
                stats_display = gr.Markdown(get_system_stats())
        
        # Results section
        gr.Markdown("## 📝 Results")
        
        with gr.Row():
            with gr.Column(scale=2):
                answer_output = gr.Textbox(
                    label="Answer",
                    interactive=False,
                    lines=10,
                    max_lines=20
                )
            
            with gr.Column(scale=1):
                metadata_output = gr.Textbox(
                    label="Query Metadata",
                    interactive=False,
                    lines=10
                )
        
        # History section
        history_output = gr.Textbox(
            label="Query History (Last 10)",
            interactive=False,
            lines=6,
            max_lines=10
        )
        
        # Footer with info
        gr.Markdown("""
        ---
        **System Information**
        - Language Support: English 🇺🇸 + Hebrew 🇮🇱
        - Query Types: Semantic | Structured | Hybrid
        - Architecture: Event-Driven (Stage B) | Hybrid Routing (Stage C)
        - Data Models: Decisions, Rules, Warnings
        """)
        
        # Event handlers
        def process_and_update(query):
            """Process query and update all outputs"""
            answer, metadata, history = process_hybrid_query(query)
            stats = get_system_stats()
            return answer, metadata, history, stats
        
        def clear_all():
            """Clear inputs and outputs"""
            return "", "", "", get_system_stats()
        
        # Connect buttons
        submit_btn.click(
            fn=process_and_update,
            inputs=query_input,
            outputs=[answer_output, metadata_output, history_output, stats_display]
        )
        
        clear_btn.click(
            fn=clear_all,
            outputs=[query_input, answer_output, metadata_output, stats_display]
        )
        
        # Auto-load stats on startup
        interface.load(fn=get_system_stats, outputs=stats_display)
    
    return interface


def main():
    """Main entry point"""
    print("\n" + "="*60)
    print("🚀 Hybrid RAG System - Gradio Web Interface")
    print("="*60)
    print("\nInitializing system...")
    
    # Initialize app
    app_instance = initialize_app()
    
    print("✅ System initialized!")
    print(f"✅ Extracted data: {app_instance.extractor.get_extraction_stats()}")
    
    # Create and launch interface
    print("\n🌐 Launching Gradio interface...")
    print("Open http://localhost:7860 in your browser\n")
    
    interface = create_gradio_interface()
    interface.launch(share=False, show_error=True)


if __name__ == "__main__":
    main()
