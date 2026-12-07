"""Label retrieval: query embedding (Azure OpenAI) + FAISS search with dedup.
Ported from the verified Colab version."""
import re

import faiss
import numpy as np

from . import config, data
from .auth import get_openai_client
from .routing import asked_terms, detect, term_groups


def label_query(q, ings):
    if ings and not any(asked_terms(i, q) for i in ings):
        return q + " most common adverse reactions incidence percent of patients clinical trials"
    return q


def embed_query(q):
    resp = get_openai_client().embeddings.create(model=config.EMBED_DEPLOYMENT, input=[q])
    v = np.array([resp.data[0].embedding], dtype="float32")
    faiss.normalize_L2(v)
    return v


def retrieve(q, k=5, min_score=0.35, fetch=2000, boost=0.15, single_only=True):
    d = data.load()
    ings = detect(q)
    boost_terms = [p for i in ings for ph in term_groups(i, q).values() for p in ph]
    v = embed_query(q)
    sc, ids = d.index.search(v, fetch)
    seen = {}
    for s, i in zip(sc[0], ids[0]):
        r = d.rows.iloc[i]
        if r.otc:
            continue
        if ings and r.ingredient not in ings:
            continue
        if single_only and not r.single_only:
            continue
        if s < min_score:
            break
        key = re.sub(r"\s+", " ", r.text.lower()).strip()
        if key in seen:
            seen[key]["n_labels"] += int(r.n_labels)
            continue
        hit = any(t in r.text.lower() for t in boost_terms)
        seen[key] = {"score": round(float(s), 3), "adj": round(float(s) + (boost if hit else 0), 3),
                     "mentions_asked_term": hit, "chunk_id": r.chunk_id, "ingredient": r.ingredient,
                     "text": r.text, "n_labels": int(r.n_labels), "latest": r.latest,
                     "set_ids": list(r.set_ids)}
    out = sorted(seen.values(), key=lambda h: h["adj"], reverse=True)[:k]
    if not out and single_only:
        return retrieve(q, k, min_score, fetch, boost, single_only=False)
    return out