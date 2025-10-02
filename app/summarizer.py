import os, re
from typing import Optional

# Optional HuggingFace summarization pipeline (if HF_SUMMARIZATION_MODEL is set)
HF_MODEL = os.getenv("HF_SUMMARIZATION_MODEL", "")
_pipe = None

def _load_hf():
    global _pipe
    if not HF_MODEL:
        return None
    try:
        from transformers import pipeline
        _pipe = pipeline("summarization", model=HF_MODEL)
        return _pipe
    except Exception as e:
        print("[summarizer] HF load failed:", e)
        return None

def lead3(text: str, max_chars: int = 800) -> str:
    # naive baseline: first 3 sentences or up to max_chars
    sents = re.split(r"(?<=[.!?])\s+", text.strip())
    out = " ".join(sents[:3]).strip()
    if len(out) > max_chars:
        out = out[:max_chars].rsplit(" ", 1)[0] + "..."
    return out

def to_hinglish(text: str) -> str:
    # simple style tweak (not translation): mix in some Hindi words
    repl = [
        (r"\bHowever\b", "Waise"),
        (r"\bTherefore\b", "Isliye"),
        (r"\bMeanwhile\b", "Isi beech"),
        (r"\bIn summary\b", "Saar yeh hai"),
        (r"\bKey points\b", "Baat ka saar"),
    ]
    for pat, rep in repl:
        text = re.sub(pat, rep, text)
    return text

def summarize(text: str, style: str = "english") -> str:
    if not text or len(text.split()) < 30:
        return text.strip()

    # Try HF pipeline if configured
    global _pipe
    if HF_MODEL and _pipe is None:
        _pipe = _load_hf()
    if _pipe is not None:
        try:
            res = _pipe(text, max_length=180, min_length=60, do_sample=False)
            s = res[0]["summary_text"].strip()
        except Exception as e:
            print("[summarizer] HF inference failed, fallback to lead3:", e)
            s = lead3(text)
    else:
        s = lead3(text)

    if style.lower().startswith("hing"):  # 'hinglish'
        s = to_hinglish(s)
    return s
