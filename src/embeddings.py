"""
Embeddings Module
=================
יצירת וקטורים בעזרת Cohere API או mock implementation.

Step 3: Embedding - יצירת וקטורים
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any
import hashlib
import re

STOP_WORDS = set(
    "a an and are as at be by can did do does for from give how i if in is it "
    "main me of on or show should that the there this to was we were what when "
    "where which who why will with you your "
    "של את על עם אם או גם כל לא מה מי איך איזה זה זו הוא היא הם יש אני אנחנו".split()
)


class EmbeddingsGenerator:
    """יוצר embeddings בעזרת Cohere API (עם fallback למדומה)."""
    
    def __init__(self, api_key: str = None):
        """
        Args:
            api_key: Cohere API key (אופציונלי - fallback למדומה)
        """
        self.api_key = api_key or os.getenv("COHERE_API_KEY", None)
        self.embedding_dim = 1024  # Cohere's default dimension
        self.cache = {}
        self.cohere_client = None
        self.use_real_api = False
        
        # נסיון ליצור Cohere client אם יש API key
        if self.api_key and self.api_key != "demo-key":
            try:
                import cohere
                self.cohere_client = cohere.ClientV2(api_key=self.api_key)
                self.use_real_api = True
                print("✓ Cohere API client initialized successfully")
            except ImportError:
                print("⚠️  Cohere library not installed. Using local embeddings.")
                print("   Install with: pip install cohere")
            except Exception as e:
                print(f"⚠️  Failed to initialize Cohere: {e}")
                print("   Using local embeddings instead")
        else:
            if not self.api_key:
                print("ℹ️  No COHERE_API_KEY found. Using local embeddings.")
                print("   Set with: export COHERE_API_KEY='your-key-here'")
    
    def generate_embedding(self, text: str, input_type: str = "search_document") -> List[float]:
        """
        יוצר embedding לטקסט בעזרת Cohere או mock.
        
        בפרויקט אמיתי זה קורא ל-Cohere API:
        response = cohere_client.embed(texts=[text])
        
        Args:
            text: הטקסט ל-embed
            
        Returns:
            וקטור embedding
        """
        
        # בדיקת cache
        text_hash = hashlib.sha256(f"{input_type}:{text}".encode()).hexdigest()
        if text_hash in self.cache:
            return self.cache[text_hash]
        
        # ניסיון להשתמש בـ Cohere API אמיתי
        if self.use_real_api and self.cohere_client:
            try:
                response = self.cohere_client.embed(
                    texts=[text],
                    model="embed-english-v3.0",
                    input_type=input_type,
                    embedding_types=["float"],
                )
                embedding = list(response.embeddings.float_[0])
                self.cache[text_hash] = embedding
                return embedding
            except Exception as e:
                print(f"⚠️  Cohere API error: {e}. Falling back to local embeddings.")
                self.use_real_api = False
        
        # fallback: local bag-of-words vector
        embedding = self._create_local_embedding(text)
        self.cache[text_hash] = embedding
        return embedding
    
    def _create_local_embedding(self, text: str) -> List[float]:
        """
        Offline fallback: a deterministic bag-of-words vector.

        Each word is hashed to a position in the vector, so texts that share
        words are similar. It matches words, not meaning.
        """
        vector = [0.0] * self.embedding_dim
        for word in re.findall(r"\w+", text.lower()):
            if len(word) < 2 or word in STOP_WORDS:
                continue
            if word.isascii() and len(word) > 3 and word.endswith("s"):
                word = word[:-1]  # Match simple English plurals.
            digest = hashlib.sha256(word.encode("utf-8")).digest()
            vector[int.from_bytes(digest[:4], "big") % self.embedding_dim] += 1.0

        magnitude = sum(x * x for x in vector) ** 0.5
        return [x / magnitude for x in vector] if magnitude else vector
    
    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        משדרגת chunks עם embeddings.
        
        Args:
            chunks: רשימת chunks מ-data_loader
            
        Returns:
            chunks עם שדה embedding
        """
        embedded_chunks = []
        
        for idx, chunk in enumerate(chunks):
            content = chunk.get("content", "")
            
            if not content:
                print(f"⚠️  chunk {chunk['id']} ריק, דילוג...")
                continue
            
            # יצירת embedding
            embedding = self.generate_embedding(content)
            
            # הוספת embedding לchunk
            chunk_with_embedding = {
                **chunk,
                "embedding": embedding,
                "embedding_dim": self.embedding_dim,
            }
            
            embedded_chunks.append(chunk_with_embedding)
            
            if (idx + 1) % 10 == 0:
                print(f"✓ {idx + 1} embeddings נוצרו")
        
        return embedded_chunks


def main():
    """Main entry point - יוצר embeddings לכל chunks."""
    
    project_root = Path(__file__).parent.parent
    
    # קריאת chunks מ-data_loader
    chunks_file = project_root / "data" / "chunks.json"
    
    if not chunks_file.exists():
        print(f"❌ לא מצאתי {chunks_file}")
        print("   הרץ קודם: python src/data_loader.py")
        return
    
    print(f"📖 קריאת chunks מ: {chunks_file}")
    with open(chunks_file, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    
    print(f"✓ נקראו {len(chunks)} chunks\n")
    
    # יצירת embeddings
    print("🧮 יצירת embeddings...")
    generator = EmbeddingsGenerator()
    
    if generator.use_real_api:
        print(f"   Using Cohere API (Real embeddings)")
    else:
        print(f"   Using local embeddings (fallback)")
    
    embedded_chunks = generator.embed_chunks(chunks)
    print(f"✓ נוצרו {len(embedded_chunks)} embeddings\n")
    
    # שמירה
    output_file = project_root / "data" / "embedded_chunks.json"
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(embedded_chunks, f, ensure_ascii=False, indent=2)
    
    print(f"💾 שמור בקובץ: {output_file}")
    print(f"\n📊 סטטיסטיקה:")
    print(f"   - chunks עם embeddings: {len(embedded_chunks)}")
    print(f"   - embedding dimension: {embedded_chunks[0].get('embedding_dim')}")
    print(f"   - בעיות (chunks ריקים): {len(chunks) - len(embedded_chunks)}")
    
    if generator.use_real_api:
        print(f"\n✓ אתם משתמשים בـ Cohere API האמיתי!")


if __name__ == "__main__":
    main()
