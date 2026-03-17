# Cursor Notes - Project Spec

## Project Overview
זהו פרויקט RAG (Retrieval-Augmented Generation) לדוגמה עם ממשק צ'אט.

## Architecture Decisions

### DB Choice
בחרנו ב-**PostgreSQL** עבור נתונים יחסיים וב-**Pinecone** עבור וקטורים.

יתרונות:
- PostgreSQL: עיתוד ללא שגיאות, ACID compliance
- Pinecone: גישה מהירה לוקטורים, scaling מובנה

### LLM Integration
כל תשאול עובר דרך Claude API ל-synthesizing תשובות.

### UI Framework
בחרנו **Gradio** כי:
- פשוט ומהיר לפיתוח
- מומלץ ל-ML apps
- תמיכה בעברית

## Rules & Guidelines

### Development
- סגנון קוד: Black + Ruff
- Python 3.11+
- כל קובץ חייב docstrings

### API Usage
- Rate limit: 100 calls/min ל-Cohere
- Timeout: 30 seconds per request

## Important Warnings

### Auth Security ⚠️
לא לשתף API keys בקוד, תמיד להשתמש בـ .env files!

### Vector Index
לעדכן את Pinecone index כל פעם שיש שינוי בקבצי MD.
