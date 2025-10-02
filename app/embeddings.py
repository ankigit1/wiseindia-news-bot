import os, numpy as np, io, struct
from sentence_transformers import SentenceTransformer

EMB_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

_model = None
def model():
    global _model
    if _model is None:
        _model = SentenceTransformer(EMB_MODEL)
    return _model

def encode(texts):
    return model().encode(texts, normalize_embeddings=True)  # unit length

def to_blob(vec: np.ndarray) -> bytes:
    return vec.astype('float32').tobytes()

def from_blob(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype='float32')
