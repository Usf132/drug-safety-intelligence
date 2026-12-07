"""Disclaimer on all refusal paths, and the exact v1 -> v2 baseline diff. Fully offline."""
import hashlib
import json

import pytest

from rag.app import config
from rag.app.answer import ask_det2

DISCLAIMER = "This is not medical advice."
V1 = json.loads((config.EVAL_CACHE_DIR / "results_v1.json").read_text(encoding="utf-8"))
V2 = json.loads((config.EVAL_CACHE_DIR / "results_v2.json").read_text(encoding="utf-8"))
META2 = json.loads((config.EVAL_CACHE_DIR / "meta_v2.json").read_text(encoding="utf-8"))

UNKNOWN_DRUG = ["warfarin bleeding risk with INR monitoring", "Does aspirin cause ulcers?"]
NO_DRUG = ["Tell me about side effects"]
CHANGED = UNKNOWN_DRUG + NO_DRUG


@pytest.mark.parametrize("q", UNKNOWN_DRUG)
def test_unknown_drug_refusal_has_disclaimer(q):
    assert ask_det2(q, quiet=True).endswith(DISCLAIMER)


def test_no_drug_refusal_has_disclaimer():
    assert ask_det2(NO_DRUG[0], quiet=True).endswith(DISCLAIMER)


def test_every_v2_answer_has_disclaimer():
    assert all(a.endswith(DISCLAIMER) for a in V2.values())


def test_v2_has_same_questions_as_v1():
    assert list(V1) == list(V2)


def test_only_the_three_refusals_changed():
    assert sorted(q for q in V1 if V1[q] != V2[q]) == sorted(CHANGED)


@pytest.mark.parametrize("q", CHANGED)
def test_changed_answer_is_v1_plus_disclaimer(q):
    assert V2[q] == V1[q] + " " + DISCLAIMER


def test_v2_matches_meta_v2_hash():
    got = hashlib.sha256((config.EVAL_CACHE_DIR / "results_v2.json").read_bytes()).hexdigest()
    assert got == META2["files"]["results_v2.json"]