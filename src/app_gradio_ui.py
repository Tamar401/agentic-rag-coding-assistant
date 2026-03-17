"""
RAG System - Gradio UI
Stage A MVP with interactive web interface
"""

import os
from pathlib import Path
from typing import List, Dict, Any
import gradio as gr

# LlamaIndex imports
from llama_index.core import Document, VectorStoreIndex, Settings
from llama_index.core.node_parser import SimpleNodeParser
from llama_index.embeddings.cohere import CohereEmbedding
from llama_index.vector_stores.pinecone import PineconeVectorStore

# Pinecone imports
from pinecone import Pinecone, ServerlessSpec

# Dotenv
from dotenv import load_dotenv

load_dotenv()


class RAGSystemGradio:
    """RAG System optimized for Gradio UI"""
    
    def __init__(self):
        """Initialize the RAG system"""
        self.cohere_api_key = os.getenv("COHERE_API_KEY")
        self.pinecone_api_key = os.getenv("PINECONE_API_KEY")
        self.pinecone_env = os.getenv("PINECONE_ENVIRONMENT", "us-east-1")
        self.pinecone_index = os.getenv("PINECONE_INDEX_NAME", "rag-index")
        
        # Validate API keys
        if not self.cohere_api_key or not self.pinecone_api_key:
            raise ValueError("Missing API keys")
        
        # Initialize Cohere embeddings
        self.embed_model = CohereEmbedding(
            api_key=self.cohere_api_key,
            model_name="embed-english-v3.0"
        )
        
        # Initialize Pinecone
        self.pc = Pinecone(api_key=self.pinecone_api_key)
        
        # Configure settings
        Settings.embed_model = self.embed_model
        
        self.vector_store = None
        self.index = None
        self.documents = []
        self.is_initialized = False
        
        # Initialize the system
        self._initialize_system()
    
    def _initialize_system(self):
        """Initialize documents and index"""
        try:
            documents = self._load_documents()
            if documents:
                nodes = self._chunk_documents(documents)
                if nodes:
                    self._create_index(nodes)
                    self.is_initialized = True
        except Exception as e:
            print(f"Warning during initialization: {e}")
    
    def _load_documents(self) -> List[Document]:
        """Load documents from agentic tool folders"""
        documents = []
        project_root = Path(__file__).parent.parent
        
        tool_dirs = [
            project_root / ".cursor",
            project_root / ".claude", 
            project_root / ".kiro"
        ]
        
        for tool_dir in tool_dirs:
            if not tool_dir.exists():
                continue
            
            for md_file in tool_dir.rglob("*.md"):
                try:
                    with open(md_file, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    if content.strip():
                        doc = Document(
                            text=content,
                            metadata={
                                "tool": tool_dir.name,
                                "file": md_file.name,
                                "path": str(md_file.relative_to(project_root)),
                            }
                        )
                        documents.append(doc)
                except Exception as e:
                    print(f"Error loading {md_file}: {e}")
        
        self.documents = documents
        return documents
    
    def _chunk_documents(self, documents: List[Document] = None) -> List:
        """Chunk documents into nodes"""
        if documents is None:
            documents = self.documents
        
        if not documents:
            return []
        
        parser = SimpleNodeParser.from_defaults(
            chunk_size=512,
            chunk_overlap=20
        )
        
        nodes = []
        for doc in documents:
            doc_nodes = parser.get_nodes_from_documents([doc])
            nodes.extend(doc_nodes)
        
        return nodes
    
    def _create_index(self, nodes: List = None):
        """Create vector index"""
        if nodes is None or not nodes:
            return False
        
        try:
            # Get or create Pinecone index
            try:
                pinecone_index = self.pc.Index(self.pinecone_index)
            except:
                self.pc.create_index(
                    name=self.pinecone_index,
                    dimension=1024,
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region=self.pinecone_env
                    )
                )
                pinecone_index = self.pc.Index(self.pinecone_index)
            
            # Create vector store
            vector_store = PineconeVectorStore(
                pinecone_index=pinecone_index
            )
            
            # Create index
            self.index = VectorStoreIndex(
                nodes=nodes,
                vector_store=vector_store,
                embed_model=self.embed_model
            )
            
            self.vector_store = vector_store
            return True
        except Exception as e:
            print(f"Error creating index: {e}")
            return False
    
    def query(self, question: str, top_k: int = 3) -> tuple:
        """
        Query the RAG system
        Returns: (answer, sources_text)
        """
        if not self.is_initialized or not self.index:
            return "System not initialized. Please load documents first.", ""
        
        if not question.strip():
            return "Please enter a question.", ""
        
        try:
            # Retrieve
            retriever = self.index.as_retriever(similarity_top_k=top_k)
            nodes = retriever.retrieve(question)
            
            if not nodes:
                return "No relevant documents found.", ""
            
            # Build answer from context
            context_text = "\n\n".join([node.get_content()[:300] for node in nodes[:3]])
            
            answer = f"""
Based on the retrieved documents:

QUESTION: {question}

CONTEXT:
{context_text}...

This information was found in your knowledge base and may help answer your question.

---
Retrieved {len(nodes)} relevant documents.
"""
            
            # Build sources text
            sources = []
            for i, node in enumerate(nodes[:3], 1):
                if hasattr(node, 'metadata'):
                    file_name = node.metadata.get('file', 'Unknown')
                    tool = node.metadata.get('tool', 'Unknown')
                    sources.append(f"{i}. {file_name} (from {tool})")
            
            sources_text = "SOURCES:\n" + "\n".join(sources)
            
            return answer, sources_text
            
        except Exception as e:
            return f"Error during query: {str(e)}", ""


# Initialize RAG system
try:
    rag = RAGSystemGradio()
    system_ready = rag.is_initialized
except Exception as e:
    print(f"Failed to initialize: {e}")
    system_ready = False


def process_query(question: str, top_k: int) -> tuple:
    """Process query and return answer and sources"""
    if not system_ready:
        return "System initialization failed. Check API keys and documents.", ""
    
    return rag.query(question, top_k=top_k)


# Create Gradio interface
def create_interface():
    """Create Gradio UI"""
    
    with gr.Blocks(title="RAG System - Stage A MVP", theme=gr.themes.Soft()) as demo:
        
        gr.Markdown("""
        # RAG System - Stage A MVP
        ## Retrieval-Augmented Generation
        
        Ask questions about documents loaded from your knowledge base.
        The system will retrieve relevant documents and provide answers based on the context.
        """)
        
        with gr.Row():
            with gr.Column(scale=2):
                gr.Markdown("### Ask a Question")
                question_input = gr.Textbox(
                    label="Your Question",
                    placeholder="e.g., What is RAG? How does Pinecone work?",
                    lines=3
                )
                
                with gr.Row():
                    top_k_slider = gr.Slider(
                        label="Number of Sources",
                        minimum=1,
                        maximum=10,
                        value=3,
                        step=1
                    )
                
                submit_btn = gr.Button("Search", variant="primary", size="lg")
            
            with gr.Column(scale=2):
                gr.Markdown("### Results")
                answer_output = gr.Textbox(
                    label="Answer",
                    lines=8,
                    interactive=False
                )
                
                sources_output = gr.Textbox(
                    label="Sources",
                    lines=4,
                    interactive=False
                )
        
        # Add system status
        gr.Markdown("---")
        if system_ready:
            status_text = f"""
            ### System Status
            - Status: **READY**
            - Documents Loaded: **{len(rag.documents)}**
            - Index Created: **Yes**
            - Embedding Model: **Cohere embed-english-v3.0**
            - Vector Store: **Pinecone**
            """
        else:
            status_text = """
            ### System Status
            - Status: **NOT READY**
            - Check API keys and document folders
            """
        
        gr.Markdown(status_text)
        
        # Connect button
        submit_btn.click(
            fn=process_query,
            inputs=[question_input, top_k_slider],
            outputs=[answer_output, sources_output]
        )
        
        # Allow Enter key to submit
        question_input.submit(
            fn=process_query,
            inputs=[question_input, top_k_slider],
            outputs=[answer_output, sources_output]
        )
    
    return demo


if __name__ == "__main__":
    print("\n" + "="*60)
    print("RAG System - Gradio UI")
    print("="*60)
    print(f"\nSystem Status: {'READY' if system_ready else 'NOT READY'}")
    print(f"Documents: {len(rag.documents)}")
    print(f"\nLaunching Gradio UI on http://127.0.0.1:7860")
    print("="*60 + "\n")
    
    demo = create_interface()
    demo.launch(server_name="127.0.0.1", server_port=7860, share=False)
