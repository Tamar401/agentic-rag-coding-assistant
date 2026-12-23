# Agentic RAG Coding Assistant

A Retrieval-Augmented Generation (RAG) system that answers questions about a project from the notes its AI coding tools leave behind (the `.cursor`, `.claude` and `.kiro` folders). It supports questions in English and Hebrew.

![A question and its answer in the web interface](screenshot.png)

The goal of the project is to build a RAG system in stages, from a working baseline to an event-driven pipeline and then to hybrid retrieval.

## Stages

| Stage | What it adds | Entry point |
|---|---|---|
| A. Baseline | LlamaIndex pipeline: load, chunk, embed with Cohere, store in Pinecone, answer with OpenAI | `src/rag_stage_a_MVP.py` |
| B. Event-driven | Independent steps connected by events, with a full audit trail for each query | `src/app_v2_event_driven.py` |
| C. Hybrid | Classifies each query as semantic, structured or hybrid, and routes it to the right engine | `src/app_v3_hybrid.py` |

## Architecture

```
Markdown notes -> chunking -> Cohere embeddings -> Pinecone
                                                      |
User query -> query analyzer --semantic--> vector search --> LLM answer
                             --structured-> decisions / rules / warnings store
```

The first steps of the stage B event flow:

![Stage B event flow: receive query, create embedding, vector search, validate results](event-flow.png)

## Tech stack

Python, LlamaIndex, Cohere, Pinecone, OpenAI, Flask

## Prerequisites

- Python 3.10 or later
- For stage A: API keys for Cohere, Pinecone and OpenAI
- Stages B and C and the web interface also run without API keys. In that case, search matches words rather than meaning, and the answer is the most relevant passages as written

## Installation

```bash
git clone https://github.com/Tamar401/agentic-rag-coding-assistant.git
cd agentic-rag-coding-assistant
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then add your API keys
```

## Usage

```bash
python src/rag_stage_a_MVP.py        # Stage A
python src/app_v2_event_driven.py    # Stage B
python src/app_v3_hybrid.py          # Stage C
python src/app_flask_hybrid.py       # Web interface at http://localhost:5000
```

Example questions:

- Semantic: `How do I install the system?`
- Structured: `List all decisions`
- Hybrid: `What decisions were made about architecture and how do I implement them?`

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/query?q=...` | Ask a question |
| POST | `/api/query` | Ask a question, with the JSON body `{"query": "..."}` |
| GET | `/api/stats` | Number of queries by type |
| GET | `/api/examples` | Example questions |

The answer is in `final_answer`, and the files it came from are in `sources`.

## Project structure

```
src/
  core/         Events, context and workflow engine
  steps/        Processing steps of the event-driven pipeline
  analyzer/     Query classification and routing
  engine/       Structured query execution
  extraction/   Extraction of decisions, rules and warnings
  database/     Structured data store
  models/       Data schemas
  templates/    Web page
data/           Chunks, embeddings and structured data
```

Diagrams: `STAGE_B_VISUALIZATION.html` (event flow) and `THREE_STAGES_COMPLETE.html` (system overview).
