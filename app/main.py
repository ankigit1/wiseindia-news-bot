import os
from typing import Optional, List
from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from . import db
from .rss_ingest import ingest_once
from .rag import ensure_embeddings, retrieve
from .summarizer import summarize

load_dotenv()

ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "http://localhost")
DEFAULT_STYLE = os.getenv("DEFAULT_STYLE", "english")
FEEDS = [u.strip() for u in os.getenv("FEEDS", "").split(",") if u.strip()]

app = FastAPI(title="Wise India News API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init_db()

class AskReq(BaseModel):
    question: str
    k: int = 5
    style: Optional[str] = None

class IngestReq(BaseModel):
    full: bool = False
    style: Optional[str] = None
    feeds: Optional[List[str]] = None

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/ingest")
def ingest(req: IngestReq):
    style = req.style or DEFAULT_STYLE
    feeds = req.feeds if req.feeds else FEEDS
    stats = ingest_once(feeds, style=style)
    n = ensure_embeddings()
    return {"ingest": stats, "embedded": n}

@app.get("/summaries")
def summaries(limit: int = 10):
    return {"items": db.get_recent(limit=limit)}

@app.post("/ask")
def ask(req: AskReq):
    style = req.style or DEFAULT_STYLE
    hits = retrieve(req.question, k=req.k)
    if not hits:
        return {"answer": "(No articles indexed yet)", "citations": []}
    ids = [aid for (aid, _) in hits]
    rows = db.get_by_ids(ids)
    # Build a naively grounded answer: summarize concatenated summaries
    context_bits = []
    citations = []
    for (aid, title, url, source, published, summary) in rows:
        if summary:
            context_bits.append(f"[{source}] {title}: {summary}")
        else:
            context_bits.append(f"[{source}] {title}")
        citations.append({"title": title, "url": url, "source": source, "published": published})
    context = "\n".join(context_bits)[:4000]
    prompt = f"""You are a factual news assistant. Read the context and answer the question concisely in bullet points. 
Each point MUST be grounded in the context and avoid speculation. If unclear, say so.
Question: {req.question}
Context:
{context}
"""
    # Use the same summarizer to compress the context into an answer-style response
    answer = summarize(prompt, style=style)
    return {"answer": answer, "citations": citations}
