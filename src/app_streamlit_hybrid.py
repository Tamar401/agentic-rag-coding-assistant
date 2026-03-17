"""
Hybrid RAG Web Interface with Streamlit
Stage C: Interactive hybrid semantic + structured querying

Combines all three stages into a single web interface:
- Stage A: Semantic search with embeddings (MVP)
- Stage B: Event-driven architecture (observable)
- Stage C: Hybrid intelligence (this interface!)

Run with: streamlit run src/app_streamlit_hybrid.py
"""

import streamlit as st
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime
from typing import Dict, Any

from src.app_v3_hybrid import HybridRAGApp


# Page config
st.set_page_config(
    page_title="Hybrid RAG System",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'app' not in st.session_state:
    st.session_state.app = HybridRAGApp()
    st.session_state.app.initialize_data()
    st.session_state.query_history = []

app = st.session_state.app
query_history = st.session_state.query_history


def format_result(result: Dict[str, Any]) -> str:
    """Format query result for display"""
    lines = []
    lines.append(f"**Query:** {result['query']}")
    lines.append(f"**Type:** {result['analysis']['type'].upper()}")
    lines.append(f"**Confidence:** {result['analysis']['confidence']:.2%}")
    lines.append("")
    lines.append("---")
    lines.append(result['final_answer'])
    lines.append("---")
    lines.append(f"⏱️ Execution time: {result['execution_time_ms']:.2f}ms")
    return "\n".join(lines)


def main():
    """Main Streamlit app"""
    
    # Header
    st.markdown("""
    # 🚀 Hybrid RAG System
    **Combining Semantic Search + Structured Queries**
    
    - **Stage A**: Semantic search with embeddings (MVP)
    - **Stage B**: Event-driven architecture (observable)  
    - **Stage C**: Hybrid intelligence (this interface!)
    """)
    
    # Sidebar
    with st.sidebar:
        st.markdown("## 📋 About")
        st.markdown("""
        This system demonstrates a hybrid RAG approach:
        
        - **Semantic Queries**: "How do I install?"
        - **Structured Queries**: "List all decisions"
        - **Hybrid Queries**: Both combined
        
        **Languages**: English 🇺🇸 + Hebrew 🇮🇱
        """)
        
        st.divider()
        
        st.markdown("## 📊 System Stats")
        stats = app.get_stats()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Queries", stats['total_queries'])
        with col2:
            st.metric("Semantic", stats['semantic_queries'])
        with col3:
            st.metric("Structured", stats['structured_queries'])
        
        st.metric("Hybrid", stats['hybrid_queries'])
        
        st.divider()
        
        st.markdown("## 💾 Data Store")
        store_stats = stats['store_stats']
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Decisions", store_stats['decisions_count'])
        with col2:
            st.metric("Rules", store_stats['rules_count'])
        with col3:
            st.metric("Warnings", store_stats['warnings_count'])
    
    # Main content
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("## 🔍 Query Interface")
        
        # Query input
        query = st.text_area(
            "Enter Your Query",
            placeholder="Ask a semantic question or request structured data...",
            height=100
        )
        
        col_submit, col_clear = st.columns(2)
        with col_submit:
            submit_btn = st.button("🚀 Process Query", use_container_width=True)
        with col_clear:
            clear_btn = st.button("🗑️ Clear History", use_container_width=True)
    
    with col2:
        st.markdown("## 📚 Examples")
        
        with st.expander("Semantic Queries"):
            st.markdown("""
            - How do I use the event-driven architecture?
            - What are the key components?
            - How do I get started?
            """)
        
        with st.expander("Structured Queries"):
            st.markdown("""
            - List all decisions
            - Show all rules with 'must'
            - Give me warnings
            - תן לי רשימה של כל ההחלטות
            """)
        
        with st.expander("Hybrid Queries"):
            st.markdown("""
            - What decisions and how to implement?
            - Show all rules and explain
            """)
    
    # Process query
    if submit_btn and query.strip():
        with st.spinner("Processing query..."):
            try:
                result = app.process_query(query)
                
                # Add to history
                timestamp = datetime.now().strftime("%H:%M:%S")
                history_entry = {
                    'time': timestamp,
                    'type': result['analysis']['type'],
                    'query': query,
                    'result': result
                }
                query_history.append(history_entry)
                
                # Display result
                st.markdown("## 📝 Result")
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.markdown(format_result(result))
                
                with col2:
                    st.markdown("### 📊 Metadata")
                    st.markdown(f"""
                    **Query ID:** {result['query_id']}
                    
                    **Type:** {result['analysis']['type'].upper()}
                    
                    **Confidence:** {result['analysis']['confidence']:.2%}
                    
                    **Data Types:** {', '.join(result['analysis']['data_types'])}
                    
                    **Time:** {result['execution_time_ms']:.2f}ms
                    """)
                    
                    if result['analysis']['filters']:
                        st.markdown(f"**Filters:** {result['analysis']['filters']}")
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
    
    if clear_btn:
        query_history.clear()
        st.rerun()
    
    # Query history
    if query_history:
        st.divider()
        st.markdown("## 📜 Query History")
        
        for i, entry in enumerate(reversed(query_history[-10:]), 1):
            with st.expander(f"[{entry['time']}] ({entry['type']}) {entry['query'][:50]}..."):
                st.markdown(format_result(entry['result']))
    
    # Footer
    st.divider()
    st.markdown("""
    ---
    **Hybrid RAG System** | Stage A (MVP) → Stage B (Event-Driven) → Stage C (This)
    
    Languages: English 🇺🇸 + Hebrew 🇮🇱 | Query Types: Semantic | Structured | Hybrid
    """)


if __name__ == "__main__":
    main()
