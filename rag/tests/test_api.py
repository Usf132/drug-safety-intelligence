"""API tests. Offline by default; the Azure-backed test needs RUN_AZURE_TESTS=1 and az login."""
import json
import os
import re

import pytest
from azure.core.exceptions import ClientAuthenticationError
from fastapi.testclient import TestClient

from rag.app import api, config

RESULTS_FILE = config.EVAL_CACHE_DIR / "results_v1.json"


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


@pytest.fixture(scope="module")
def client():
    with TestClient(api.app) as c:     # runs the lifespan (loads data once)
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok" and r.json()["data_loaded"] is True


def test_health_makes_no_azure_call(client, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("Azure credential used by /health")
    monkeypatch.setattr("rag.app.auth.get_credential", boom)
    monkeypatch.setattr("rag.app.auth.get_openai_client", boom)
    assert client.get("/health").status_code == 200


@pytest.mark.parametrize("q,expected", [
    ("warfarin bleeding risk with INR monitoring", "refuse_unknown_drug"),
    ("Tell me about side effects", "no_drug"),
    ("What is the maximum daily dose of ibuprofen?", "pure_oos"),
])
def test_offline_refusals(client, q, expected):
    r = client.post("/ask", json={"question": q})
    assert r.status_code == 200
    body = r.json()
    assert body["route"] == expected
    assert body["question"] == q
    assert body["answer"]


def test_question_is_stripped_in_response(client):
    r = client.post("/ask", json={"question": "  Tell me about side effects  "})
    assert r.status_code == 200
    assert r.json()["question"] == "Tell me about side effects"


def test_exactly_500_chars_is_accepted(client):
    r = client.post("/ask", json={"question": "a" * 500})
    assert r.status_code == 200
    assert r.json()["route"] == "no_drug"


@pytest.mark.parametrize("payload", [
    {"question": ""},
    {"question": "   \t\n  "},
    {"question": "a" * 501},
    {},
], ids=["empty", "whitespace-only", "501-chars", "missing-field"])
def test_invalid_questions_rejected(client, payload):
    assert client.post("/ask", json=payload).status_code == 422


def test_azure_failure_returns_503(client, monkeypatch):
    def fail(*a, **k):
        raise ClientAuthenticationError("simulated: not logged in")
    monkeypatch.setattr("rag.app.api.ask_det2", fail)
    r = client.post("/ask", json={"question": "What are the side effects of Zoloft?"})
    assert r.status_code == 503


def test_refusal_still_works_when_azure_is_down(client, monkeypatch):
    def boom(*a, **k):
        raise ClientAuthenticationError("simulated: not logged in")
    monkeypatch.setattr("rag.app.auth.get_credential", boom)
    monkeypatch.setattr("rag.app.auth.get_openai_client", boom)
    r = client.post("/ask", json={"question": "warfarin bleeding risk with INR monitoring"})
    assert r.status_code == 200 and r.json()["route"] == "refuse_unknown_drug"


def test_data_not_loaded_returns_503(client):
    original = api.app.state.data_ok
    api.app.state.data_ok = False
    try:
        assert client.post("/ask", json={"question": "Tell me about side effects"}).status_code == 503
        assert client.get("/health").json()["status"] == "degraded"
    finally:
        api.app.state.data_ok = original


@pytest.mark.skipif(os.getenv("RUN_AZURE_TESTS") != "1",
                    reason="set RUN_AZURE_TESTS=1 to run Azure-backed tests")
def test_azure_backed_question_matches_baseline(client):
    q = "Does lisinopril cause cough?"
    base = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    r = client.post("/ask", json={"question": q})
    assert r.status_code == 200
    assert r.json()["route"] == "ok"
    assert norm(r.json()["answer"]) == norm(base[q])