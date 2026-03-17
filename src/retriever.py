"""
Retriever Module
================
חיפוש וקטורי ופילטרים.

Step 5: Retrieve - מציאת chunks רלוונטיים
Step 6: Postprocessing - עיצוב התוצאות
"""

import json
from pathlib import Path
from typing import List, Dict, Any


class Retriever:
    """משחזר מידע מה-vector store."""
    
    def __init__(self, vector_store_file: str):
        """
        Args:
            vector_store_file: נתיב לקובץ ה-vector store
        """
        self.vector_store_file = vector_store_file
        self.vectors = []
        self.chunks_map = {}  # מיפוי chunk_id -> content
        self.load_store()
    
    def load_store(self) -> None:
        """טוען את ה-vector store מקובץ."""
        try:
            with open(self.vector_store_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self.vectors = data.get("vectors", [])
            print(f"[OK] Vector store loaded with {len(self.vectors)} vectors")
        except FileNotFoundError:
            print(f"[ERROR] Could not find {self.vector_store_file}")
    
    def retrieve(
        self,
        query_vector: List[float],
        top_k: int = 3,
        min_score: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        חיפוש וקטורי עם postprocessing.
        
        Args:
            query_vector: וקטור השאלה
            top_k: כמה תוצאות להחזיר
            min_score: ציון מינימום (confidence threshold)
            
        Returns:
            רשימה של תוצאות עם content
        """
        if not self.vectors:
            return []
        
        # חישוב similarity scores
        scores = []
        for i, entry in enumerate(self.vectors):
            score = self._cosine_similarity(query_vector, entry["vector"])
            scores.append((i, score))
        
        # מיון והחזרת top_k
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # סינון לפי min_score
        valid_scores = [(i, s) for i, s in scores if s >= min_score]
        
        # פלט
        results = []
        for idx, score in valid_scores[:top_k]:
            entry = self.vectors[idx]
            results.append({
                "id": entry["id"],
                "score": round(score, 4),
                "tool": entry["metadata_extra"].get("source_tool"),
                "file": entry["metadata_extra"].get("source_file"),
                "preview": entry["metadata_extra"].get("content_preview"),
            })
        
        return results
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """חישוב cosine similarity."""
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        return (dot_product + 1) / 2  # תרגום ל-0-1
    
    def postprocess(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        עיצוב התוצאות עבור תשובה.
        
        Args:
            results: תוצאות חיפוש
            
        Returns:
            מבנה מובנה לתשובה
        """
        if not results:
            return {
                "status": "no_results",
                "message": "לא מצאתי תוצאות רלוונטיות",
                "confidence": 0.0,
                "results": []
            }
        
        # חישוב confidence ממוצע
        avg_score = sum(r["score"] for r in results) / len(results)
        
        # קביעת סטטוס
        if avg_score > 0.7:
            status = "high_confidence"
        elif avg_score > 0.5:
            status = "medium_confidence"
        else:
            status = "low_confidence"
        
        return {
            "status": status,
            "confidence": round(avg_score, 4),
            "results": results,
            "recommendation": self._get_recommendation(status)
        }
    
    def _get_recommendation(self, status: str) -> str:
        """מחזיר המלצה על בסיס ה-status."""
        recommendations = {
            "high_confidence": "✓ אני בטוח בתשובה הזו",
            "medium_confidence": "⚠️ ייתכן שחיפוש נוסף יעזור",
            "low_confidence": "❓ אם אתה לא מרוצה, נסה לשאול בצורה אחרת",
        }
        return recommendations.get(status, "")


class QueryEmbedder:
    """יוצר embedding לשאילתה."""
    
    def __init__(self):
        pass
    
    def embed_query(self, query: str) -> List[float]:
        """
        יצירת embedding לשאילתה.
        בפרויקט אמיתי: קריאה ל-Cohere API
        
        Args:
            query: השאלה של המשתמש
            
        Returns:
            וקטור embedding
        """
        import random
        import hashlib
        
        # seed בהתאם לשאילתה
        random.seed(hash(query) % (2**32))
        
        # יצירת וקטור אקראי
        vector = [random.gauss(0, 1) for _ in range(1024)]
        
        # נורמליזציה
        magnitude = sum(x**2 for x in vector) ** 0.5
        vector = [x / magnitude for x in vector]
        
        return vector


def main():
    """Main entry point - בדיקה של retriever."""
    
    project_root = Path(__file__).parent.parent
    store_file = project_root / "data" / "vector_store.json"
    
    # בדיקה שה-store קיים
    if not store_file.exists():
        print(f"❌ לא מצאתי {store_file}")
        print("   הרץ קודם את כל השלבים הקודמים")
        return
    
    # בנייה של retriever
    print("🔍 בנייה של retriever...")
    retriever = Retriever(str(store_file))
    
    # בדיקה עם שאילתה לדוגמה
    print("\n📝 בדיקה עם שאילתה לדוגמה...")
    embedder = QueryEmbedder()
    
    test_queries = [
        "אז איך מתקינים את המערכת?",
        "מה הם החלטות ה-architecture?",
        "איזה חוקים צריך לעקוב?"
    ]
    
    for query in test_queries:
        print(f"\n💬 שאילתה: {query}")
        
        # יצירת embedding לשאילתה
        query_embedding = embedder.embed_query(query)
        
        # חיפוש
        results = retriever.retrieve(query_embedding, top_k=3, min_score=0.3)
        
        # עיצוב
        processed = retriever.postprocess(results)
        
        print(f"📊 סטטוס: {processed['status']}")
        print(f"📈 Confidence: {processed['confidence']}")
        print(f"💡 {processed['recommendation']}")
        print(f"📋 {len(processed['results'])} תוצאות:")
        
        for r in processed['results']:
            print(f"   - [{r['score']}] {r['tool']}/{r['file']}: {r['preview']}")


if __name__ == "__main__":
    main()
