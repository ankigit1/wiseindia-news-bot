# Wise India – News Summarizer & Chat (FastAPI)

A small, local-first pipeline to:
- Ingest RSS feeds
- Extract & deduplicate full-text
- Summarize in English/Hinglish
- Store in SQLite with embeddings
- Serve summaries and **Q&A with citations** via FastAPI

## Quickstart

```bash
# 1) Create venv
python -m venv .venv && source .venv/bin/activate  # on Windows: .venv\Scripts\activate

# 2) Install deps
pip install -r requirements.txt

# 3) Configure
cp .env.example .env
# Edit .env (feeds, domain for CORS, model options)

# 4) Run server
uvicorn app.main:app --reload --port 8000

# 5) Open endpoints
# GET  http://localhost:8000/health
# POST http://localhost:8000/ingest        (optional JSON {"full": true} to force re-embed)
# GET  http://localhost:8000/summaries?limit=10
# POST http://localhost:8000/ask           body: {"question": "What happened today in tech?", "k": 5, "style": "hinglish"}
```

### Notes
- **Summarizer options**: Local HuggingFace model (set `HF_SUMMARIZATION_MODEL`) or a simple Lead-3 fallback.
- **Embeddings**: `sentence-transformers` MiniLM by default (downloads on first use).
- **Storage**: SQLite `data/news.db` + cached embeddings.

**WordPress integration**: Install the provided plugin and set your API host URL in its settings.
