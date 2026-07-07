"""
recall.py — 'have we dealt with this before?' in milliseconds (guide §11).

The guide's real fleet uses local embeddings (vectors) for semantic recall. To
keep THIS repo dependency-free and runnable anywhere, recall here is a keyword /
BM25-ish scorer over the plain-text note store. It's the same *shape* — embed
the task, find the closest notes, feed them to the agent as context — just with
a lexical scorer standing in for the embedding model.

    ┌───────────────────────── THE SWAP ─────────────────────────┐
    │ To go semantic: replace `_score` with cosine similarity over │
    │ a small LOCAL embedding model (e.g. sentence-transformers or  │
    │ fastembed). Recall is high-volume/low-stakes -> local tier.   │
    │ Everything calling recall() stays unchanged.                  │
    └───────────────────────────────────────────────────────────────┘
"""
from __future__ import annotations

import math
import re
from collections import Counter

from memory.store import list_notes

_WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def _score(query_tokens: Counter, doc_tokens: list[str], df: Counter, n_docs: int) -> float:
    """A tiny TF-IDF-ish overlap score. Rare shared words count for more."""
    doc_counts = Counter(doc_tokens)
    score = 0.0
    for term, q_tf in query_tokens.items():
        if term not in doc_counts:
            continue
        idf = math.log((n_docs + 1) / (df.get(term, 0) + 1)) + 1.0
        score += q_tf * doc_counts[term] * idf
    return score


def recall(task_text: str, k: int = 8) -> list[dict]:
    """Return up to k stored notes most relevant to task_text, best first.

    Each hit: {'path', 'topic', 'body', 'score'}. Zero-score notes are dropped.
    """
    notes = list_notes()
    if not notes:
        return []

    # Precompute document frequency across the store (for the IDF weighting).
    docs = [(path, meta, body, _tokens(f"{meta.get('topic','')} {body}")) for path, meta, body in notes]
    df: Counter = Counter()
    for _, _, _, toks in docs:
        for term in set(toks):
            df[term] += 1

    q = Counter(_tokens(task_text))
    scored = []
    for path, meta, body, toks in docs:
        s = _score(q, toks, df, len(docs))
        if s > 0:
            scored.append({"path": path, "topic": meta.get("topic", ""), "body": body, "score": round(s, 3)})
    scored.sort(key=lambda h: h["score"], reverse=True)
    return scored[:k]
