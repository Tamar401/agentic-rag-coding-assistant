"""
Vector Store Module
===================
שמירה וניהול של וקטורים (Pinecone integration).

Step 4: VectorStoreIndex - אינדקסציה של המידע
"""

import json
from pathlib import Path
from typing import List, Dict, Any
import math


class VectorStore:
    """מנהל וקטורים ותשאולים - מדומה עבור demo (בפרויקט אמיתי: Pinecone)."""
    
    def __init__(self, dimension: int = 1024):
        """
        Args:
            dimension: גודל הוקטור
        """
        self.dimension = dimension
        self.vectors = []  # רשימה של וקטורים עם metadata
        self.metadata_index = {}  # אינדקס מהיר
    
    def add_vectors(self, chunks: List[Dict[str, Any]]) -> None:
        """
        הוספת וקטורים לstore.
        
        Args:
            chunks: רשימה של chunks עם embeddings
        """
        for chunk in chunks:
            if "embedding" not in chunk:
                print(f"⚠️  chunk {chunk.get('id')} ללא embedding, דילוג")
                continue
            
            vector_entry = {
                "id": chunk.get("id"),
                "vector": chunk.get("embedding"),
                "metadata": chunk.get("metadata", {}),
                "metadata_extra": {
                    "source_tool": chunk.get("tool"),
                    "source_file": chunk.get("file"),
                    "chunk_index": chunk.get("chunk_index"),
                    "content_preview": chunk.get("content", "")[:100],
                }
            }
            
            self.vectors.append(vector_entry)
            self.metadata_index[chunk.get("id")] = len(self.vectors) - 1
        
        print(f"✓ {len(self.vectors)} וקטורים הוספו לstore")
    
    def search(self, query_vector: List[float], top_k: int = 3) -> List[Dict[str, Any]]:
        """
        חיפוש כדומים הקרוביים (similarity search).
        
        Args:
            query_vector: וקטור השאלה
            top_k: כמה תוצאות להחזיר
            
        Returns:
            רשימה של הresults הקרובים ביותר
        """
        if not self.vectors:
            return []
        
        # חישוב cosine similarity עם כל וקטור
        scores = []
        for i, vector_entry in enumerate(self.vectors):
            score = self._cosine_similarity(query_vector, vector_entry["vector"])
            scores.append((i, score))
        
        # מיון לפי ציון (מגבוה לנמוך)
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # החזרת top_k תוצאות
        results = []
        for idx, score in scores[:top_k]:
            entry = self.vectors[idx]
            results.append({
                "id": entry["id"],
                "score": score,
                "metadata": entry["metadata"],
                "metadata_extra": entry["metadata_extra"],
            })
        
        return results
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        חישוב cosine similarity בין שני וקטורים.
        
        Args:
            vec1, vec2: וקטורים
            
        Returns:
            ציון קרבה (0-1)
        """
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        
        # וקטורים מנורמלים כבר, אז לא צריך לחלק בגדלים
        similarity = dot_product
        
        # תרגום ל-0-1 range (cosine similarity יכול להיות שלילי)
        return (similarity + 1) / 2
    
    def save_index(self, filepath: str) -> None:
        """
        שמירה של ה-index לקובץ (במקום Pinecone לעת הזו).
        
        Args:
            filepath: הנתיב לשמירה
        """
        data = {
            "dimension": self.dimension,
            "vector_count": len(self.vectors),
            "vectors": self.vectors,
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Index שמור ל: {filepath}")
    
    def load_index(self, filepath: str) -> None:
        """
        קריאה של ה-index מקובץ.
        
        Args:
            filepath: הנתיב לקריאה
        """
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        self.dimension = data.get("dimension", 1024)
        self.vectors = data.get("vectors", [])
        
        # בנייה של metadata index
        for idx, entry in enumerate(self.vectors):
            self.metadata_index[entry["id"]] = idx
        
        print(f"✓ Index קרא עם {len(self.vectors)} וקטורים")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        קבלת סטטיסטיקות על ה-store.
        
        Returns:
            דיקשנרי עם סטטיסטיקות
        """
        if not self.vectors:
            return {"count": 0, "tools": []}
        
        # ספירה לפי tool
        tools_count = {}
        for entry in self.vectors:
            tool = entry["metadata_extra"].get("source_tool", "unknown")
            tools_count[tool] = tools_count.get(tool, 0) + 1
        
        return {
            "total_vectors": len(self.vectors),
            "dimension": self.dimension,
            "tools": tools_count,
        }


def main():
    """Main entry point - בנייה של vector index."""
    
    project_root = Path(__file__).parent.parent
    
    # קריאת embedded chunks
    chunks_file = project_root / "data" / "embedded_chunks.json"
    
    if not chunks_file.exists():
        print(f"❌ לא מצאתי {chunks_file}")
        print("   הרץ קודם: python src/embeddings.py")
        return
    
    print(f"📖 קריאת embedded chunks מ: {chunks_file}")
    with open(chunks_file, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    
    print(f"✓ נקראו {len(chunks)} chunks\n")
    
    # בנייה של vector store
    print("🔧 בנייה של vector store...")
    store = VectorStore(dimension=1024)
    store.add_vectors(chunks)
    
    # שמירה
    output_file = project_root / "data" / "vector_store.json"
    store.save_index(str(output_file))
    
    # סטטיסטיקות
    stats = store.get_stats()
    print(f"\n📊 סטטיסטיקה:")
    print(f"   - וקטורים כוללים: {stats['total_vectors']}")
    print(f"   - dimension: {stats['dimension']}")
    print(f"   - לפי tool: {stats['tools']}")


if __name__ == "__main__":
    main()
