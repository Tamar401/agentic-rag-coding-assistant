"""
Main Application - Gradio Chat Interface
========================================
ממשק צ'אט עם Gradio לשאיבת שאלות וקבלת תשובות.

זרימה שלמה:
1. משתמש שואל שאלה
2. וקטור את השאלה
3. חיפוש וקטורי בVector Store
4. Postprocessing של התוצאות
5. Synthesis - ניסוח תשובה
6. הצגה למשתמש
"""

import json
import sys
from pathlib import Path
from typing import Tuple

# import modules
sys.path.insert(0, str(Path(__file__).parent))

from embeddings import EmbeddingsGenerator
from vector_store import VectorStore
from retriever import Retriever, QueryEmbedder
from llm import LLMSynthesizer

try:
    import gradio as gr
except ImportError:
    print("❌ Gradio לא מותקן. הרץ: pip install gradio")
    sys.exit(1)


class RAGApp:
    """אפליקציית RAG עם ממשק Gradio."""
    
    def __init__(self):
        """אתחול האפליקציה."""
        self.project_root = Path(__file__).parent.parent
        self.retriever = None
        self.query_embedder = None
        self.synthesizer = None
        self.chat_history = []
        
        # אתחול של כל הרכיבים
        self._initialize_components()
    
    def _initialize_components(self) -> None:
        """טעינה של כל הרכיבים."""
        store_file = self.project_root / "data" / "vector_store.json"
        
        if not store_file.exists():
            raise FileNotFoundError(
                f"Vector store לא קיים: {store_file}\n"
                "הרץ קודם את כל השלבים: data_loader, embeddings, vector_store"
            )
        
        print("⏳ טוען components...")
        
        # Retriever
        self.retriever = Retriever(str(store_file))
        
        # Query Embedder
        self.query_embedder = QueryEmbedder()
        
        # LLM Synthesizer
        self.synthesizer = LLMSynthesizer()
        
        print("✓ כל ה-components טעונים בהצלחה")
    
    def process_query(self, user_input: str) -> Tuple[str, list]:
        """
        עיבוד של שאילתה מ-start to finish.
        
        Args:
            user_input: השאלה של המשתמש
            
        Returns:
            (תשובה, רשימה של מקורות)
        """
        
        # בדיקות בסיסיות
        if not user_input or len(user_input.strip()) == 0:
            return "⚠️ אנא שאל שאלה חוקית", []
        
        if len(user_input) > 1000:
            return "⚠️ השאלה ארוכה מדי (מקסימום 1000 תווים)", []
        
        # שלב 1: יצירת embedding לשאילתה
        try:
            query_embedding = self.query_embedder.embed_query(user_input)
        except Exception as e:
            return f"❌ שגיאה ביצירת embedding: {str(e)}", []
        
        # שלב 2: חיפוש וקטורי
        try:
            raw_results = self.retriever.retrieve(
                query_embedding,
                top_k=3,
                min_score=0.3
            )
        except Exception as e:
            return f"❌ שגיאה בחיפוש: {str(e)}", []
        
        # שלב 3: Postprocessing
        try:
            processed = self.retriever.postprocess(raw_results)
        except Exception as e:
            return f"❌ שגיאה ב-postprocessing: {str(e)}", []
        
        # שלב 4: Synthesis
        try:
            answer = self.synthesizer.synthesize(
                user_input,
                processed["results"],
                processed["confidence"]
            )
        except Exception as e:
            return f"❌ שגיאה ב-synthesis: {str(e)}", []
        
        # שלב 5: ולידציה
        try:
            validated = self.synthesizer.validate_answer(answer)
            if not validated["is_valid"]:
                print(f"⚠️ בעיה בולידציה: {validated['validation']}")
        except Exception as e:
            print(f"⚠️ בעיה בולידציה: {str(e)}")
        
        # בנייה של תוצאה סופית
        answer_text = answer.get("answer", "לא הצלחתי ליצור תשובה")
        
        # בנייה של display עבור מקורות
        sources_display = []
        for source in answer.get("sources", []):
            source_str = (
                f"📄 {source['tool']}/{source['file']} "
                f"(relevance: {source['relevance']:.2%})"
            )
            sources_display.append(source_str)
        
        # הוספה ל-chat history
        self.chat_history.append({
            "role": "user",
            "content": user_input,
            "timestamp": len(self.chat_history)
        })
        self.chat_history.append({
            "role": "assistant",
            "content": answer_text,
            "confidence": answer.get("confidence"),
            "sources": answer.get("sources"),
            "timestamp": len(self.chat_history)
        })
        
        return answer_text, sources_display
    
    def reset_chat(self) -> None:
        """ניקוי history של הצ'אט."""
        self.chat_history = []


def create_interface() -> gr.Blocks:
    """יצירת ממשק Gradio."""
    
    app = RAGApp()
    
    with gr.Blocks(title="RAG Chat Agent - תשאול סמנטי", theme=gr.themes.Soft()) as interface:
        
        gr.Markdown("""
        # 🤖 RAG Chat Agent
        ### מערכת תשאול סמנטי עם תעוד
        
        שאל שאלות על הפרויקט והAgentיתן לך תשובה בהתאם לתיעוד הקיים.
        """)
        
        with gr.Row():
            with gr.Column(scale=3):
                # שדה קלט
                query_input = gr.Textbox(
                    label="🔍 שאלתך",
                    placeholder="איך מתקינים את המערכת?",
                    lines=2,
                    max_lines=5
                )
                
                # כפתור שליחה
                submit_btn = gr.Button("📤 שלח", variant="primary")
        
        with gr.Row():
            # תוצאה
            with gr.Column(scale=3):
                answer_output = gr.Textbox(
                    label="✅ תשובה",
                    lines=8,
                    max_lines=12,
                    interactive=False
                )
            
            # מקורות
            with gr.Column(scale=1):
                sources_output = gr.Textbox(
                    label="📚 מקורות",
                    lines=8,
                    max_lines=12,
                    interactive=False
                )
        
        with gr.Row():
            clear_btn = gr.Button("🗑️ ניקוי", variant="secondary")
        
        # לוגיקה
        def on_submit(query: str) -> Tuple[str, str]:
            """כשמשתמש שולח שאילתה."""
            answer, sources = app.process_query(query)
            sources_text = "\n".join(sources) if sources else "אין מקורות"
            return answer, sources_text
        
        def on_clear():
            """כשמשתמש לוחץ Clear."""
            app.reset_chat()
            return "", ""
        
        # חיבור האירועים
        submit_btn.click(
            on_submit,
            inputs=[query_input],
            outputs=[answer_output, sources_output]
        )
        
        query_input.submit(
            on_submit,
            inputs=[query_input],
            outputs=[answer_output, sources_output]
        )
        
        clear_btn.click(
            on_clear,
            outputs=[answer_output, sources_output]
        )
        
        # דוגמאות
        gr.Examples(
            examples=[
                ["איך מתקינים את המערכת?"],
                ["מה הם החלטות ה-architecture?"],
                ["איזה כללים צריך לעקוב?"],
                ["מה עם ה-security warnings?"],
            ],
            inputs=[query_input],
            label="💡 דוגמאות לשאלות",
            cache_examples=False
        )
    
    return interface


def main():
    """Main entry point."""
    print("🚀 התחלת ה-RAG Chat Agent...")
    print()
    
    try:
        interface = create_interface()
        print("✓ ממשק Gradio בנוי בהצלחה")
        print()
        print("🌐 הממשק זמין בכתובת: http://localhost:7860")
        print("📝 הקלד שאלה והלחץ Enter או על הכפתור 'שלח'")
        print()
        
        # הפעלה
        interface.launch(
            share=False,
            show_error=True,
            server_name="127.0.0.1",
            server_port=7860
        )
    
    except FileNotFoundError as e:
        print(f"❌ שגיאה: {str(e)}")
        print()
        print("📝 steps ההכנה:")
        print("   1. python src/data_loader.py")
        print("   2. python src/embeddings.py")
        print("   3. python src/vector_store.py")
        print("   4. python src/app.py")
    
    except Exception as e:
        print(f"❌ שגיאה בהפעלה: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
