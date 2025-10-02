import os, hashlib, feedparser, trafilatura
from datetime import datetime
from urllib.parse import urlparse
from . import db
from .summarizer import summarize

def _hash(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8', 'ignore')).hexdigest()

def parse_published(entry):
    # Try common fields
    if 'published_parsed' in entry and entry.published_parsed:
        return datetime(*entry.published_parsed[:6]).isoformat()
    return entry.get('published') or entry.get('updated') or ''

def extract_text(url):
    try:
        downloaded = trafilatura.fetch_url(url, no_ssl=True)
        if not downloaded:
            return ''
        return trafilatura.extract(downloaded,
                                   include_formatting=False,
                                   include_images=False,
                                   include_links=False) or ''
    except Exception as e:
        print("[ingest] extract failed for", url, e)
        return ''

def ingest_once(feeds: list[str], style: str = "english") -> dict:
    count_new, count_total = 0, 0
    for feed in feeds:
        parsed = feedparser.parse(feed)
        source = urlparse(feed).netloc
        for e in parsed.entries:
            count_total += 1
            url = e.get('link')
            title = e.get('title', '').strip()
            published = parse_published(e)
            content = extract_text(url) if url else ''
            if not url or not title or not content:
                continue
            chash = _hash(content[:2000])  # cheap dedupe
            article_id, is_new = db.upsert_article(url, title, source, published, content, chash)
            if is_new:
                # initial summary
                s = summarize(content, style=style)
                db.set_summary(article_id, s, style)
                count_new += 1
    return {"new": count_new, "seen": count_total - count_new, "total": count_total}
