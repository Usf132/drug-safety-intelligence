"""Answer regression tests against the saved baseline (results_v1.json).
Offline: questions answered without Azure (refusals).
Azure: questions needing a query embedding; run with RUN_AZURE_TESTS=1 and a valid az login."""
import hashlib
import json
import os
import re

import pytest

from rag.app import config
from rag.app.answer import ask_det2
from rag.app.routing import pure_oos, route

V1_FILE = config.EVAL_CACHE_DIR / "results_v1.json"
RESULTS_FILE = config.EVAL_CACHE_DIR / "results_v2.json"   # active baseline
META_V2_FILE = config.EVAL_CACHE_DIR / "meta_v2.json"
META_FILE = config.EVAL_CACHE_DIR / "meta.json"

if not RESULTS_FILE.exists():
    raise FileNotFoundError(f"{RESULTS_FILE} not found. Run: python -m rag.app.storage")

BASE = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def needs_azure(q):
    return route(q)["status"] == "ok" and not pure_oos(q)


OFFLINE = [q for q in BASE if not needs_azure(q)]
ONLINE = [q for q in BASE if needs_azure(q)]

azure_only = pytest.mark.skipif(
    os.getenv("RUN_AZURE_TESTS") != "1", reason="set RUN_AZURE_TESTS=1 to run Azure-backed tests")


def test_results_file_matches_meta_hash():
    meta = json.loads(META_FILE.read_text(encoding="utf-8"))
    assert hashlib.sha256(V1_FILE.read_bytes()).hexdigest() == meta["files"]["results_v1.json"]


def test_results_v2_matches_meta_v2_hash():
    meta = json.loads(META_V2_FILE.read_text(encoding="utf-8"))
    assert hashlib.sha256(RESULTS_FILE.read_bytes()).hexdigest() == meta["files"]["results_v2.json"]


def test_baseline_has_39_questions():
    assert len(BASE) == 39


@pytest.mark.parametrize("q", OFFLINE, ids=[q[:60] for q in OFFLINE])
def test_answer_offline(q):
    assert norm(ask_det2(q, quiet=True)) == norm(BASE[q])


@azure_only
@pytest.mark.parametrize("q", ONLINE, ids=[q[:60] for q in ONLINE])
def test_answer_azure(q):
    assert norm(ask_det2(q, quiet=True)) == norm(BASE[q])