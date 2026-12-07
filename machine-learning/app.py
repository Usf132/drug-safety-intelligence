"""Drug Safety Platform - report severity API.

POST /predict        -> one report
POST /predict/batch  -> up to 1000 reports
GET  /health, GET /model-info
"""
import json
import os
import warnings
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Union

import joblib
import numpy as np
import pandas as pd
import sklearn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

MODEL_DIR = Path(os.getenv("MODEL_DIR", Path(__file__).parent / "model"))
model = joblib.load(MODEL_DIR / "severity_model.joblib")
info = json.loads((MODEL_DIR / "severity_model_info.json").read_text())

if info.get("sklearn_version") != sklearn.__version__:
    warnings.warn(
        f"Model trained with scikit-learn {info.get('sklearn_version')} "
        f"but server runs {sklearn.__version__}. Pin the same version in requirements.txt."
    )

NUM_COLS: List[str] = info["num_cols"]
CAT_COLS: List[str] = info["cat_cols"]
RX_COLS: List[str] = info["rx_cols"]
RX_LOOKUP = {c[3:].strip().lower(): c for c in RX_COLS}          # "rx_Nausea" -> "nausea"
KNOWN = {c: set(v) for c, v in info.get("categories", {}).items()}
THRESHOLD: float = info["threshold"]
LOW_HI, MED_HI = info["risk_tiers"]

AGE_EDGES = [2, 12, 18, 40, 65, 110]
AGE_LABELS = ["baby", "child", "teen", "adult", "mid", "senior"]

app = FastAPI(title="Drug Safety - Severity Model", version="1.0")


class Report(BaseModel):
    age_years: Optional[float] = Field(None, description="Patient age in years")
    weight_kg: Optional[float] = None
    sex: Optional[str] = Field(None, description="M / F / unknown")
    occp_cod: Optional[Union[str, int, float]] = Field(None, description="Reporter occupation code, e.g. 5")
    reporter_country: Optional[str] = Field(None, description="e.g. US")
    occr_country: Optional[str] = Field(None, description="Country where the event occurred, e.g. GB")
    drug_name: Optional[str] = Field(None, description="e.g. DUPILUMAB")
    drug_class_name: Optional[str] = None
    reactions: List[str] = Field(default_factory=list, description="MedDRA reaction terms, e.g. ['Nausea','Sepsis']")
    n_reactions: Optional[int] = Field(None, description="Optional; defaults to len(reactions)")
    receive_date: Optional[date] = Field(None, description="YYYY-MM-DD (only the month is used)")


class Prediction(BaseModel):
    severe_probability: float
    predicted_severe: bool
    risk_tier: str
    threshold: float
    unseen_values: Dict[str, str] = {}


class BatchRequest(BaseModel):
    reports: List[Report] = Field(..., max_length=1000)


def _clean(v, upper=False) -> str:
    if v is None:
        return "unknown"
    s = str(v).strip()
    if not s or s.lower() in ("unknown", "nan", "none"):
        return "unknown"
    return s.upper() if upper else s


def _occp(v) -> str:
    # training data stores the occupation code as a float string, e.g. "5.0"
    if v is None or str(v).strip() == "":
        return "unknown"
    try:
        return str(float(v))
    except (TypeError, ValueError):
        return _clean(v)


def _age_group(age: float) -> str:
    if np.isnan(age):
        return "nan"
    for hi, lab in zip(AGE_EDGES, AGE_LABELS):
        if 0 < age <= hi:
            return lab
    return "nan"


def build_frame(reports: List[Report]) -> pd.DataFrame:
    rows = []
    for r in reports:
        age = r.age_years if r.age_years is not None and 0 <= r.age_years <= 110 else np.nan
        wt = r.weight_kg if r.weight_kg is not None and 1 <= r.weight_kg <= 300 else np.nan
        terms = {t.strip() for t in r.reactions if t and t.strip()}
        rc, oc = _clean(r.reporter_country, True), _clean(r.occr_country, True)

        row = {
            "age_years": age,
            "weight_kg": wt,
            "n_reactions": r.n_reactions if r.n_reactions is not None else len(terms),
            "same_country": int(rc != "unknown" and rc == oc),
            "month": r.receive_date.month if r.receive_date else np.nan,
            "sex": _clean(r.sex, True),
            "occp_cod": _occp(r.occp_cod),
            "reporter_country": rc,
            "occr_country": oc,
            "drug_name": _clean(r.drug_name, True),
            "drug_class_name": _clean(r.drug_class_name),
            "age_group": _age_group(age),
        }
        row.update({c: 0 for c in RX_COLS})
        for t in terms:
            col = RX_LOOKUP.get(t.lower())
            if col:
                row[col] = 1
        rows.append(row)
    return pd.DataFrame(rows)[NUM_COLS + CAT_COLS]


def _tier(p: float) -> str:
    return "low" if p < LOW_HI else "medium" if p < MED_HI else "high"


def _predict(reports: List[Report]) -> List[Prediction]:
    X = build_frame(reports)
    probs = model.predict_proba(X)[:, 1]
    out = []
    for i, p in enumerate(probs):
        unseen = {c: str(X.iloc[i][c]) for c in ("drug_name", "drug_class_name", "reporter_country", "occr_country")
                  if c in KNOWN and X.iloc[i][c] != "unknown" and X.iloc[i][c] not in KNOWN[c]}
        out.append(Prediction(severe_probability=round(float(p), 4), predicted_severe=bool(p >= THRESHOLD),
                              risk_tier=_tier(float(p)), threshold=THRESHOLD, unseen_values=unseen))
    return out


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/model-info")
def model_info():
    keys = ("model_name", "target", "trained_at", "sklearn_version", "threshold", "risk_tiers", "test_metrics")
    return {**{k: info.get(k) for k in keys}, "n_reaction_terms": len(RX_COLS),
            "reaction_terms": [c[3:] for c in RX_COLS]}


@app.post("/predict", response_model=Prediction)
def predict(report: Report):
    try:
        return _predict([report])[0]
    except Exception as e:  # noqa
        raise HTTPException(status_code=500, detail=f"prediction failed: {e}")


@app.post("/predict/batch", response_model=List[Prediction])
def predict_batch(req: BatchRequest):
    try:
        return _predict(req.reports)
    except Exception as e:  # noqa
        raise HTTPException(status_code=500, detail=f"prediction failed: {e}")
