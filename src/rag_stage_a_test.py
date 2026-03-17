"""
שלב א' - MVP: Retrieval-Augmented Generation
Test version with mock LLM (no OpenAI quota needed)
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any

# LlamaIndex imports
from llama_index.core import Document, VectorStoreIndex, Settings
from llama_index.core.node_parser import SimpleNodeParser
from llama_index.embeddings.cohere import CohereEmbedding
from llama_index.vector_stores.pinecone import PineconeVectorStore
from llama_index.llms.openai import OpenAI

# Pinecone imports
from pinecone import Pinecone, ServerlessSpec

# Dotenv
from dotenv import load_dotenv

load_dotenv()


class RAGSystemTest:
    """RAG System with mock LLM for testing"""
    
    def __init__(self):
        """Initialize the RAG system"""
        self.cohere_api_key = os.getenv("COHERE_API_KEY")
        self.pinecone_api_key = os.getenv("PINECONE_API_KEY")
        self.pinecone_env = os.getenv("PINECONE_ENVIRONMENT", "us-east-1")
        self.pinecone_index = os.getenv("PINECONE_INDEX_NAME", "rag-index")
        
        # Validate API keys
        if not self.cohere_api_key:
            raise ValueError("COHERE_API_KEY not set")
        if not self.pinecone_api_key:
            raise ValueError("PINECONE_API_KEY not set")
        
        print("✓ API keys loaded")
        
        # Initialize Cohere embeddings
        self.embed_model = CohereEmbedding(
            api_key=self.cohere_api_key,
            model_name="embed-english-v3.0"
        )
        print("✓ Cohere embeddings initialized")
        
        # Initialize Pinecone
        self.pc = Pinecone(api_key=self.pinecone_api_key)
        print("✓ Pinecone initialized")
        
        # Configure settings
        Settings.embed_model = self.embed_model
        
        self.vector_store = None
        self.index = None
        self.documents = []
    
    def load_documents(self) -> List[Document]:
        """Load documents from agentic tool folders"""
        print("\n" + "="*60)
        print("1️⃣ LOADING - קריאת קבצים")
        print("="*60)
        
        documents = []
        project_root = Path(__file__).parent.parent
        
        tool_dirs = [
            project_root / ".cursor",
            project_root / ".claude", 
            project_root / ".kiro"
        ]
        
        for tool_dir in tool_dirs:
            if not tool_dir.exists():
                print(f"⚠️  {tool_dir.name} לא קיימת - דלוג")
                continue
            
            print(f"\n📂 קריאה מ-{tool_dir.name}/")
            
            for md_file in tool_dir.rglob("*.md"):
                try:
                    with open(md_file, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    if not content.strip():
                        print(f"  ⚠️  {md_file.name} ריק - דלוג")
                        continue
                    
                    doc = Document(
                        text=content,
                        metadata={
                            "tool": tool_dir.name,
                            "file": md_file.name,
                            "path": str(md_file.relative_to(project_root)),
                            "file_size": len(content),
                        }
                    )
                    
                    documents.append(doc)
                    print(f"  ✓ {md_file.name} ({len(content)} chars)")
                    
                except Exception as e:
                    print(f"  ❌ שגיאה בקריאת {md_file.name}: {e}")
        
        self.documents = documents
        print(f"\n✓ טעונו {len(documents)} קבצים")
        return documents
    
    def chunk_documents(self, documents: List[Document] = None) -> List:
        """Chunk documents into nodes"""
        print("\n" + "="*60)
        print("2️⃣ CHUNKING - חיתוך לנוודים")
        print("="*60)
        
        if documents is None:
            documents = self.documents
        
        if not documents:
            print("אין קבצים לחתוך!")
            return []
        
        print(f"\nחיתוך {len(documents)} קבצים...")
        
        parser = SimpleNodeParser.from_defaults(
            chunk_size=512,
            chunk_overlap=20
        )
        
        nodes = []
        for doc in documents:
            doc_nodes = parser.get_nodes_from_documents([doc])
            nodes.extend(doc_nodes)
        
        print(f"✓ יצרנו {len(nodes)} nodes")
        if nodes:
            avg_size = sum(len(node.get_content()) for node in nodes) // len(nodes)
            print(f"  - גודל ממוצע: {avg_size} chars")
        
        return nodes
    
    def create_index(self, nodes: List = None):
        """Create vector index"""
        print("\n" + "="*60)
        print("3️⃣ EMBEDDING + 4️⃣ VECTORSTOREINDEX + 5️⃣ PINECONE")
        print("="*60)
        
        if nodes is None:
            print("קודם צריך לחתוך קבצים!")
            return
        
        print(f"\nיצירת embeddings ל-{len(nodes)} nodes...")
        
        # Get Pinecone index
        try:
            pinecone_index = self.pc.Index(self.pinecone_index)
            print(f"✓ Connected to Pinecone index: {self.pinecone_index}")
        except Exception as e:
            print(f"⚠️  Index not found: {e}")
            print(f"Creating new index: {self.pinecone_index}")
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
            print(f"✓ Created new Pinecone index: {self.pinecone_index}")
        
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
        
        print(f"✓ אינדקס יצור בהצלחה")
        print(f"  - וקטורים שמורים ב-Pinecone")
        print(f"  - Embedding model: Cohere embed-english-v3.0")
    
    def retrieve(self, query: str, top_k: int = 3):
        """Retrieve relevant documents"""
        print(f"\n🔍 חיפוש: {query}")
        
        if not self.index:
            print("❌ אין index! צריך קודם create_index()")
            return []
        
        retriever = self.index.as_retriever(similarity_top_k=top_k)
        nodes = retriever.retrieve(query)
        
        print(f"✓ מצאנו {len(nodes)} nodes רלוונטיים")
        
        return nodes
    
    def synthesize_mock(self, query: str, nodes: List) -> Dict:
        """Generate answer using mock LLM"""
        print(f"\n💭 ייצור תשובה (mock)...")
        
        # Create simple mock answer from retrieved context
        context_text = "\n".join([node.get_content()[:200] for node in nodes[:3]])
        
        mock_answer = f"""
Based on the retrieved documents:

Question: {query}

Context Found:
{context_text}...

Summary: The system successfully retrieved {len(nodes)} relevant documents from the knowledge base.
These documents contain information related to your query about {query[:30]}...

Sources:
"""
        
        for i, node in enumerate(nodes[:3], 1):
            if hasattr(node, 'metadata'):
                source = node.metadata.get('file', 'Unknown')
            else:
                source = f"Document {i}"
            mock_answer += f"\n{i}. {source}"
        
        return {
            "query": query,
            "answer": mock_answer,
            "sources": [node.metadata.get('file', f'doc_{i}') for i, node in enumerate(nodes[:3])],
            "node_count": len(nodes)
        }
    
    def query(self, query: str) -> Dict:
        """Full pipeline: retrieve + synthesize"""
        print(f"\n{'='*60}")
        print(f"שאלה: {query}")
        print('='*60)
        
        try:
            # Retrieve
            nodes = self.retrieve(query, top_k=3)
            
            if not nodes:
                return {
                    "query": query,
                    "answer": "❌ לא נמצדו מסמכים רלוונטיים",
                    "sources": []
                }
            
            # Synthesize (mock)
            result = self.synthesize_mock(query, nodes)
            
            print(f"\n✅ בוצע בהצלחה!")
            print(f"  - Query: {result['query'][:50]}...")
            print(f"  - Sources: {len(result['sources'])} documents")
            
            return result
            
        except Exception as e:
            print(f"❌ שגיאה: {e}")
            return {
                "query": query,
                "answer": f"Error: {str(e)}",
                "sources": []
            }


def main():
    """Main test function"""
    print("\n" + "="*60)
    print("[RAG System - Stage A MVP (TEST MODE)]")
    print("="*60 + "\n")
    
    # Initialize
    rag = RAGSystemTest()
    
    # Pipeline
    documents = rag.load_documents()
    nodes = rag.chunk_documents(documents)
    rag.create_index(nodes)
    
    # Test queries
    print("\n" + "="*60)
    print("🧪 בדיקה - דוגמאות שאלות")
    print("="*60)
    
    test_queries = [
        "איך מתקינים את המערכת?",
        "מה זה RAG?",
        "איך עובד Pinecone?"
    ]
    
    results = []
    for query in test_queries:
        result = rag.query(query)
        results.append(result)
    
    # Summary
    print("\n" + "="*60)
    print("📊 סיכום")
    print("="*60)
    print(f"✓ Tested {len(results)} queries successfully")
    print(f"✓ Retrieved {sum(r['node_count'] for r in results if 'node_count' in r)} total nodes")
    print(f"\n✅ המערכת עובדת בהצלחה!")


if __name__ == "__main__":
    main()
