"""
Data Loader Module
==================
Loads markdown files from AI tools and prepares them for embedding.

Step 1: Loading - טעינת קבצי MD מתיקיות
Step 2: Chunking - חלוקה ל-chunks
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime


class DocumentLoader:
    """טוען קבצי MD מתיקיות של כלים שונים."""
    
    def __init__(self, project_root: str):
        """
        Args:
            project_root: נתיב לשורש הפרויקט
        """
        self.project_root = Path(project_root)
        self.tools = {
            "cursor": self.project_root / ".cursor",
            "claude": self.project_root / ".claude",
            "kiro": self.project_root / ".kiro",
        }
    
    def load_all_documents(self) -> List[Dict[str, Any]]:
        """
        טוען את כל קבצי ה-MD.
        
        Returns:
            רשימה של דיקשנריים עם metadata + content
        """
        documents = []
        
        for tool_name, tool_path in self.tools.items():
            if not tool_path.exists():
                print(f"⚠️  Tool path לא קיים: {tool_path}")
                continue
            
            # מצא את כל קבצי ה-MD בתיקייה
            md_files = tool_path.glob("*.md")
            
            for md_file in md_files:
                try:
                    content = md_file.read_text(encoding="utf-8")
                    doc = {
                        "tool": tool_name,
                        "file": md_file.name,
                        "file_path": str(md_file),
                        "content": content,
                        "loaded_at": datetime.now().isoformat(),
                    }
                    documents.append(doc)
                    print(f"✓ טעון: {tool_name}/{md_file.name}")
                except Exception as e:
                    print(f"✗ שגיאה בטעינת {md_file}: {e}")
        
        return documents


class DocumentChunker:
    """חותך טקסט ל-chunks עם overlap."""
    
    def __init__(self, chunk_size: int = 512, overlap: int = 50):
        """
        Args:
            chunk_size: גודל chunk בתווים (בערך)
            overlap: מספר תווים לחפיפה בין chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_text(self, text: str) -> List[str]:
        """
        חתיכת טקסט ל-chunks עם overlap.
        
        Args:
            text: הטקסט לחתוך
            
        Returns:
            רשימה של chunks
        """
        if not text or len(text) == 0:
            return []
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk = text[start:end].strip()
            
            if chunk:  # רק אם לא ריק
                chunks.append(chunk)
            
            # עבור לחלק הבא עם overlap
            start = end - self.overlap if end < len(text) else len(text)
        
        return chunks
    
    def process_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        מעבדת רשימת מסמכים וחותכת אותם.
        
        Args:
            documents: רשימה של דיקשנריים עם content
            
        Returns:
            רשימה של chunks עם metadata
        """
        chunks_data = []
        chunk_id = 0
        
        for doc in documents:
            text = doc.get("content", "")
            chunks = self.chunk_text(text)
            
            for chunk_idx, chunk in enumerate(chunks):
                chunk_id += 1
                chunk_data = {
                    "id": f"chunk-{chunk_id:04d}",
                    "tool": doc.get("tool"),
                    "file": doc.get("file"),
                    "chunk_index": chunk_idx,
                    "content": chunk,
                    "metadata": {
                        "source_tool": doc.get("tool"),
                        "source_file": doc.get("file"),
                        "loaded_at": doc.get("loaded_at"),
                    }
                }
                chunks_data.append(chunk_data)
        
        return chunks_data


def main():
    """Main entry point - טוען, חותך, ושומר chunks."""
    
    project_root = Path(__file__).parent.parent
    
    # שלב 1: טעינה
    print("📂 שלב 1: טעינת קבצים...")
    loader = DocumentLoader(project_root)
    documents = loader.load_all_documents()
    print(f"✓ טעונו {len(documents)} מסמכים\n")
    
    # שלב 2: חתיכה
    print("✂️  שלב 2: חתיכת טקסט...")
    chunker = DocumentChunker(chunk_size=512, overlap=50)
    chunks = chunker.process_documents(documents)
    print(f"✓ נוצרו {len(chunks)} chunks\n")
    
    # שמירה
    output_file = project_root / "data" / "chunks.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    
    print(f"💾 שמור בקובץ: {output_file}")
    print(f"📊 סטטיסטיקה:")
    print(f"   - מסמכים: {len(documents)}")
    print(f"   - Chunks: {len(chunks)}")
    print(f"   - גודל ממוצע לchunk: {sum(len(c['content']) for c in chunks) // len(chunks)} תווים")


if __name__ == "__main__":
    main()
