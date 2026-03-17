"""
שלב א' - MVP: Retrieval-Augmented Generation
=============================================

חלק ראשון - הכנת הנתונים:
1️⃣ Loading - קריאת קבצי MD מ-Agentic Coding tools
2️⃣ Chunking - חיתוך ל-Nodes
3️⃣ Embedding - Cohere embeddings
4️⃣ VectorStoreIndex - אינדקס וקטורי
5️⃣ Pinecone - שמירת וקטורים

חלק שני - תשאול והסקה:
1️⃣ Retrieve - חיפוש וקטורי
2️⃣ Postprocessing - עיצוב תוצאות
3️⃣ Synthesizing - תשובה מ-LLM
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


class RAGSystem:
    """
    Retrieval-Augmented Generation System
    לפי הנחיות הפרויקט - שלב א' MVP
    """
    
    def __init__(self):
        """Initialize the RAG system with all components"""
        self.cohere_api_key = os.getenv("COHERE_API_KEY")
        self.pinecone_api_key = os.getenv("PINECONE_API_KEY")
        self.pinecone_env = os.getenv("PINECONE_ENVIRONMENT", "us-west-2")
        self.pinecone_index = os.getenv("PINECONE_INDEX_NAME", "rag-index")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        
        # Validate API keys
        if not self.cohere_api_key:
            raise ValueError("COHERE_API_KEY not set")
        if not self.pinecone_api_key:
            raise ValueError("PINECONE_API_KEY not set")
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY not set")
        
        print("✓ API keys loaded")
        
        # Initialize Cohere embeddings
        self.embed_model = CohereEmbedding(
            api_key=self.cohere_api_key,
            model_name="embed-english-v3.0"
        )
        print("✓ Cohere embeddings initialized")
        
        # Initialize Pinecone (new API)
        self.pc = Pinecone(api_key=self.pinecone_api_key)
        print("✓ Pinecone initialized")
        
        # Initialize OpenAI LLM
        self.llm = OpenAI(
            api_key=self.openai_api_key,
            model="gpt-3.5-turbo"
        )
        print("✓ OpenAI LLM initialized")
        
        # Configure settings
        Settings.embed_model = self.embed_model
        Settings.llm = self.llm
        
        self.vector_store = None
        self.index = None
        self.documents = []
    
    # ========== חלק ראשון: הכנת הנתונים ==========
    
    def load_documents(self) -> List[Document]:
        """
        1️⃣ Loading - קריאת קבצי MD מ-Agentic tools
        
        טעינת קבצי ה-MD מתיקיות:
        - .cursor/
        - .claude/
        - .kiro/
        """
        print("\n" + "="*60)
        print("1️⃣ LOADING - קריאת קבצים")
        print("="*60)
        
        documents = []
        project_root = Path(__file__).parent.parent
        
        # תיקיות Agentic tools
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
            
            # קריאת כל קבצי MD
            for md_file in tool_dir.rglob("*.md"):
                try:
                    with open(md_file, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    if not content.strip():
                        print(f"  ⚠️  {md_file.name} ריק - דלוג")
                        continue
                    
                    # יצירת Document עם metadata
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
        
        print(f"\n✓ טעונו {len(documents)} קבצים")
        self.documents = documents
        return documents
    
    def chunk_documents(self, documents: List[Document] = None) -> List:
        """
        2️⃣ Chunking - חיתוך ל-Nodes
        
        שימוש ב-SimpleNodeParser לחיתוך לחתיכות
        עם שמירת metadata
        """
        print("\n" + "="*60)
        print("2️⃣ CHUNKING - חיתוך לנוודים")
        print("="*60)
        
        if documents is None:
            documents = self.documents
        
        # Parser settings
        parser = SimpleNodeParser(
            chunk_size=512,  # גודל chunk
            chunk_overlap=20  # חפיפה
        )
        
        print(f"\nחיתוך {len(documents)} קבצים...")
        nodes = parser.get_nodes_from_documents(documents)
        
        print(f"✓ יצרנו {len(nodes)} nodes")
        print(f"  - גודל ממוצע: {sum(len(n.get_content()) for n in nodes) // len(nodes)} chars")
        
        return nodes
    
    def create_index(self, nodes: List = None):
        """
        3️⃣ Embedding + 4️⃣ VectorStoreIndex + 5️⃣ Pinecone
        
        - Cohere embeddings לכל node
        - שמירה ב-Pinecone
        - יצירת VectorStoreIndex
        """
        print("\n" + "="*60)
        print("3️⃣ EMBEDDING + 4️⃣ VECTORSTOREINDEX + 5️⃣ PINECONE")
        print("="*60)
        
        if nodes is None:
            print("קודם צריך לחתוך קבצים: chunk_documents()")
            return
        
        print(f"\nיצירת embeddings ל-{len(nodes)} nodes...")
        
        # Get Pinecone index object
        try:
            pinecone_index = self.pc.Index(self.pinecone_index)
            print(f"✓ Connected to Pinecone index: {self.pinecone_index}")
        except Exception as e:
            print(f"⚠️  Index not found: {e}")
            print(f"Creating new index: {self.pinecone_index}")
            self.pc.create_index(
                name=self.pinecone_index,
                dimension=1024,  # Cohere embed-english-v3.0 dimensions
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region=self.pinecone_env  # Use region from .env
                )
            )
            pinecone_index = self.pc.Index(self.pinecone_index)
            print(f"✓ Created new Pinecone index: {self.pinecone_index}")
        
        # יצירת Pinecone vector store
        vector_store = PineconeVectorStore(
            pinecone_index=pinecone_index
        )
        
        # יצירת index
        self.index = VectorStoreIndex(
            nodes=nodes,
            vector_store=vector_store,
            embed_model=self.embed_model
        )
        
        self.vector_store = vector_store
        
        print(f"✓ אינדקס יצור בהצלחה")
        print(f"  - וקטורים שמורים ב-Pinecone")
        print(f"  - Embedding model: Cohere embed-english-v3.0")
    
    # ========== חלק שני: תשאול והסקה ==========
    
    def retrieve(self, query: str, top_k: int = 3):
        """
        1️⃣ Retrieve - חיפוש וקטורי
        
        חיפוש בוקטורים הקשורים לשאלה
        """
        if not self.index:
            print("❌ צריך ליצור אינדקס קודם")
            return None
        
        print(f"\n🔍 חיפוש: {query}")
        
        # חיפוש בוקטורים
        retriever = self.index.as_retriever(similarity_top_k=top_k)
        nodes = retriever.retrieve(query)
        
        print(f"✓ מצאנו {len(nodes)} nodes רלוונטיים")
        
        return nodes
    
    def synthesize(self, query: str, nodes: List):
        """
        2️⃣ Postprocessing + 3️⃣ Synthesizing
        
        - עיצוב התוצאות
        - שליחה ל-LLM לייצור תשובה
        """
        if not self.index:
            print("❌ צריך ליצור אינדקס קודם")
            return None
        
        print(f"\n💭 ייצור תשובה...")
        
        # יצירת query engine
        query_engine = self.index.as_query_engine()
        
        # קבלת תשובה
        response = query_engine.query(query)
        
        print(f"✓ תשובה נוצרה")
        
        return response
    
    def query(self, query: str) -> Dict[str, Any]:
        """
        שאלה מלאה: Retrieve -> Postprocess -> Synthesize
        """
        print("\n" + "="*60)
        print(f"שאלה: {query}")
        print("="*60)
        
        # Retrieve
        nodes = self.retrieve(query, top_k=3)
        
        if not nodes:
            return {"error": "No relevant documents found"}
        
        # Synthesize
        response = self.synthesize(query, nodes)
        
        return {
            "query": query,
            "answer": str(response),
            "sources": [
                {
                    "file": n.metadata.get("file"),
                    "tool": n.metadata.get("tool"),
                }
                for n in nodes
            ]
        }


def main():
    """Main entry point"""
    
    print("\n" + "="*60)
    print("🚀 RAG System - שלב א' MVP")
    print("="*60)
    
    try:
        # Initialize system
        rag = RAGSystem()
        
        # חלק ראשון: הכנת הנתונים
        documents = rag.load_documents()
        nodes = rag.chunk_documents(documents)
        rag.create_index(nodes)
        
        # חלק שני: תשאול
        print("\n" + "="*60)
        print("🧪 בדיקה - דוגמאות שאלות")
        print("="*60)
        
        test_queries = [
            "איך מתקינים את המערכת?",
            "מה ההחלטות הטכניות שהתקבלו?",
            "מה הם ה-best practices?"
        ]
        
        for query in test_queries:
            result = rag.query(query)
            if "error" not in result:
                print(f"\n✓ תשובה:\n{result['answer'][:200]}...")
                print(f"מקורות: {', '.join([s['file'] for s in result['sources']])}")
        
        print("\n✓ המערכת עובדת!")
        
    except Exception as e:
        print(f"\n❌ שגיאה: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
