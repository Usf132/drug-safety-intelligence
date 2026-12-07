"""Routing regression tests. Cases come from the verified local baseline cache."""
import hashlib
import json

import pytest

from rag.app import config
from rag.app.routing import pure_oos, route

CASES_FILE = config.EVAL_CACHE_DIR / "cases.json"
META_FILE = config.EVAL_CACHE_DIR / "meta.json"

if not CASES_FILE.exists():
    raise FileNotFoundError(
        f"{CASES_FILE} not found. Run: python -m rag.app.storage")

ROUTING = json.loads(CASES_FILE.read_text(encoding="utf-8"))["routing"]


def classify(q):
    r = route(q)
    return "pure_oos" if (r["status"] == "ok" and pure_oos(q)) else r["status"]


def test_cases_file_matches_meta_hash():
    meta = json.loads(META_FILE.read_text(encoding="utf-8"))
    got = hashlib.sha256(CASES_FILE.read_bytes()).hexdigest()
    assert got == meta["files"]["cases.json"]


def test_all_16_routing_cases_present():
    assert len(ROUTING) == 16


@pytest.mark.parametrize("case", ROUTING, ids=[c["q"][:60] for c in ROUTING])
def test_routing_case(case):
    assert classify(case["q"]) == case["expected"]