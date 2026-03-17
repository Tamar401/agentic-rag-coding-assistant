# Claude Code Notes

## System Design

### RAG Pipeline Components
1. **Document Loading**: טעינת קבצי MD
2. **Chunking**: חלוקה לחלקים עם overlap
3. **Embedding**: יצירת וקטורים בעזרת Cohere
4. **Vector Store**: שמירה ב-Pinecone
5. **Retrieval**: חיפוש דומים וקטורי
6. **Synthesis**: ניסוח תשובה ב-LLM

### Chat Interface Rules

#### UI/UX
- כל מסך בעברית חייב **RTL** (Right-to-Left)
- למעט קוד, נתיבי API, ו-IDs
- צבע ראשי: כחול עמוק (#1E40AF)

#### Response Format
- תשובות חייבות להיות קצרות וברורות
- אם לא מצאנו מידע - להודות על זה במפורש
- אם confidence נמוך - להציע חיפוש חוזר

### Dependencies
```
llamaindex >= 0.9.0
gradio >= 4.0
cohere >= 4.0
pinecone >= 4.0
python-dotenv >= 1.0
```

## Development Workflow
כל פיצ'ור חדש צריך:
1. Branch חדש
2. Tests
3. Code review
4. Merge ל-main
