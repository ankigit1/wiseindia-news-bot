import numpy as np
from typing import List, Tuple
from . import db, embeddings as E

def ensure_embeddings():
    rows = db.get_all_with_content()
    texts, ids = [], []
    for (aid, title, url, source, published, content) in rows:
        # Check if embedding exists by try fetch; simplest: compute and overwrite (idempotent)
        ids.append(aid)
        texts.append(content)
    if not texts:
        return 0
    X = E.encode(texts)
    for aid, vec in zip(ids, X):
        db.put_embedding(aid, E.to_blob(np.array(vec)))
    return len(ids)

def retrieve(question: str, k: int = 5) -> List[Tuple[int, float]]:
    # brute-force cosine (vectors are normalized)
    with db.get_conn() as con:
        cur = con.cursor()
        cur.execute("SELECT article_id, vector FROM embeddings")
        rows = cur.fetchall()
    if not rows:
        return []
    qv = E.encode([question])[0]
    sims = []
    for aid, blob in rows:
        vec = E.from_blob(blob)
        score = float(np.dot(qv, vec))
        sims.append((aid, score))
    sims.sort(key=lambda x: x[1], reverse=True)
    return sims[:k]
