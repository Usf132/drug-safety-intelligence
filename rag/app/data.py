"""Data loading: label chunks and sections, FAERS tables, FAISS index.
Downloads go to the local cache and never overwrite existing files."""
import io
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np
import pandas as pd

from . import config, storage

INGREDIENTS = ["acetaminophen", "amoxicillin", "atorvastatin", "ibuprofen",
               "lisinopril", "metformin", "omeprazole", "sertraline"]

R_CHUNKS = "rag/documents/drug_labels/chunks.parquet"
R_SMAP = "rag/documents/drug_labels/section_map.parquet"
R_ORDER = "rag/embeddings/drug_labels/chunk_order.parquet"
R_ELIG = "rag/embeddings/drug_labels/chunk_eligibility.parquet"
R_INDEX = "rag/indexes/drug_labels_aoai/faiss_flatip.index"
R_PAIRS = "gold/analytical_datasets/drug_reaction_pairs.csv"
R_DIMDRUG = "gold/dimension_tables/dim_drug.csv"
R_FACT = "gold/fact_tables/fact_drug_safety.csv"

N_REPORTS_FILE = config.CACHE_DIR / "derived" / "n_reports.json"

# OTC-style label text (excluded from answers)
OTC_MARK = re.compile(
    r"stomach bleeding warning|drug facts|ask a doctor|stop use|do not use|"
    r"when using this product|keep out of reach", re.I)


def join_chunks(texts):
    """Join overlapping chunks of one section, removing the overlap."""
    out = texts[0]
    for t in texts[1:]:
        ov = 0
        for k in range(min(200, len(out), len(t)), 19, -1):
            if out.endswith(t[:k]):
                ov = k
                break
        out += t[ov:] if ov else " " + t
    return out


@dataclass
class Data:
    rows: pd.DataFrame      # one row per chunk, same order as the FAISS index
    sec: pd.DataFrame       # sections (space-joined text), non-OTC, for term checks
    SEC2: pd.DataFrame      # sections (overlap-removed text), for excerpts
    lab: pd.DataFrame       # section_hash -> set_id
    smap: pd.DataFrame
    pairs: pd.DataFrame
    single: dict            # ingredient -> Series(reaction_term -> reports)
    combo: dict             # ingredient -> combination pair-report count
    n_reports: dict         # ingredient -> single-ingredient report count
    known_drugs: set
    index: object           # faiss index


def _read_parquet(remote):
    return pd.read_parquet(storage.download_cached(remote))


def _n_reports() -> dict:
    """Per-drug report counts. Computed once from the fact table (in memory), then cached."""
    if N_REPORTS_FILE.exists():
        return json.loads(N_REPORTS_FILE.read_text(encoding="utf-8"))
    raw = storage.read_bytes(R_FACT)
    fact = pd.read_csv(io.BytesIO(raw), usecols=["report_id", "drug_name"]).drop_duplicates()
    del raw
    dn = fact.drug_name.astype(str).str.upper().str.strip()
    out = {}
    for ing in INGREDIENTS:
        m = (~dn.str.contains("\\", regex=False)) & dn.str.startswith(ing.upper())
        out[ing] = int(m.sum())
    N_REPORTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(N_REPORTS_FILE, "x", encoding="utf-8") as f:   # 'x' = never overwrite
        json.dump(out, f, indent=2)
    return out


@lru_cache(maxsize=1)
def load() -> Data:
    chunks = _read_parquet(R_CHUNKS)
    smap = _read_parquet(R_SMAP)
    order = _read_parquet(R_ORDER)
    elig = _read_parquet(R_ELIG)
    assert (chunks.chunk_id.values == order.chunk_id.values).all(), "order mismatch"
    assert (chunks.chunk_id.values == elig.chunk_id.values).all(), "eligibility mismatch"

    rows = chunks.copy()
    rows["ingredient"] = order.canonical_ingredient.values
    rows["single_only"] = elig.single_ingredient_only.values
    src = (smap.groupby("section_hash")
           .agg(n_labels=("set_id", "nunique"),
                set_ids=("set_id", lambda s: list(s.unique()[:3])),
                latest=("effective_date", "max"))
           .reset_index())
    rows = rows.merge(src, on="section_hash", how="left")
    assert len(rows) == len(chunks)

    # sections with space-joined text (used by term checks)
    sec = (rows.sort_values(["section_hash", "chunk_seq"]).groupby("section_hash")
           .agg(ingredient=("ingredient", "first"), single=("single_only", "all"),
                text=("text", lambda x: " ".join(x))).reset_index())
    sec["low"] = sec.text.str.lower()
    sec["otc"] = sec.text.str.contains(OTC_MARK)
    otc_hashes = set(sec.loc[sec.otc, "section_hash"])
    rows["otc"] = rows.section_hash.isin(otc_hashes)
    sec = sec[~sec.otc].reset_index(drop=True)
    lab = smap[["section_hash", "set_id"]].drop_duplicates()

    # sections with overlap-removed text (used by excerpts)
    g = rows.sort_values(["section_hash", "chunk_seq"]).groupby("section_hash")
    SEC2 = pd.DataFrame({
        "ingredient": g.ingredient.first(),
        "single": g.single_only.all(),
        "otc": g.otc.any(),
        "n_labels": g.n_labels.first(),
        "latest": g.latest.first(),
        "set_id": g.set_ids.first().map(
            lambda x: x[0] if isinstance(x, (list, np.ndarray)) and len(x) else None),
        "text": g.text.apply(lambda s: join_chunks(list(s))),
    }).reset_index()

    # FAERS
    pairs = pd.read_csv(storage.download_cached(R_PAIRS))
    pairs["dn"] = pairs.drug_name.astype(str).str.upper().str.strip()
    parts = pairs.dn.str.split("\\", regex=False)
    pairs["n_parts"] = parts.str.len()
    single, combo = {}, {}
    for ing in INGREDIENTS:
        U = ing.upper()
        is_single = (pairs.n_parts == 1) & pairs.dn.str.startswith(U)
        is_combo = (pairs.n_parts > 1) & parts.apply(lambda ps: any(p.startswith(U) for p in ps))
        single[ing] = (pairs[is_single].groupby("reaction_term")
                       .report_count.sum().sort_values(ascending=False))
        combo[ing] = int(pairs[is_combo].report_count.sum())

    dimdrug = pd.read_csv(storage.download_cached(R_DIMDRUG))
    known = {n for n in dimdrug.drug_name.dropna().astype(str).str.upper()
             if n.isalpha() and len(n) >= 5}

    index = faiss.read_index(str(storage.download_cached(R_INDEX)))
    assert index.ntotal == len(rows) and index.d == 1536, (index.ntotal, index.d)

    return Data(rows=rows, sec=sec, SEC2=SEC2, lab=lab, smap=smap, pairs=pairs,
                single=single, combo=combo, n_reports=_n_reports(),
                known_drugs=known, index=index)


EXPECTED_N_REPORTS = {"acetaminophen": 3130, "amoxicillin": 5478, "atorvastatin": 4610,
                      "ibuprofen": 16729, "lisinopril": 2559, "metformin": 15876,
                      "omeprazole": 5693, "sertraline": 10435}

if __name__ == "__main__":
    d = load()
    print("chunks:", len(d.rows), "| index vectors:", d.index.ntotal)
    print("sections:", len(d.SEC2), "| usable:", int((d.SEC2.single & ~d.SEC2.otc).sum()),
          "| otc sections excluded:", int(d.rows.drop_duplicates("section_hash").otc.sum()))
    print("n_reports:", d.n_reports)
    print("n_reports matches Colab:", d.n_reports == EXPECTED_N_REPORTS)
    print("sertraline reactions:", len(d.single["sertraline"]),
          "| combo pair-reports (metformin):", d.combo["metformin"])
    print("known drug names:", len(d.known_drugs))
    print("OK")