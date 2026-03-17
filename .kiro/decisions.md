# Kiro - Critical Decisions & Warnings

## Recent Decisions (Feb 2026)

### Authentication Handling
**Decision**: JWT tokens should be rotated every 7 days
**Reason**: Security best practice
**Status**: ACTIVE ✓

⚠️ **WARNING**: לא לשנות את ה-hook של JWT בלי בדיקה מלא!
הפעולה הזו עלולה לשבור sessions של משתמשים קיימים.

### Chunk Size Strategy
**Decision**: Default chunk_size = 512 tokens, overlap = 50 tokens
**Rationale**: Balance בין context מספיק להפרדה טובה
**Context**: תוצאות עשרות של experiments

### Error Handling Strategy
**Decision**: כל exception צריך Log + Retry mechanism
**Retry Logic**: 
- Exponential backoff: 1s, 2s, 4s, 8s (max 3 retries)
- לא לחזור על network errors עם 5XX status

## Sensitive Areas 🔴

### 1. Vector Index Sync
**Area**: Data Management
**Severity**: HIGH
**Note**: אם מוחקים מ-Pinecone בלי backup - מיוד אבדו metadata

**Action**: תמיד לשמור snapshot לפני הנקה גדולה

### 2. Rate Limiting
**Area**: API Integration
**Severity**: MEDIUM
**Note**: Cohere API יחסם אם ניחזור יותר מ-100 calls/min

**Action**: להוסיף queue mechanism

## Timeline & Status

| Component | Status | Last Updated |
|-----------|--------|--------------|
| MVP - Semantic Search | ✓ DONE | 2026-02-10 |
| Event-Driven Refactor | 🔄 IN PROGRESS | 2026-02-15 |
| Structured Extraction | 📋 TODO | 2026-02-20 |
