"""FastAPI service: GET /health, POST /ask.
Data loads once at startup (lifespan). /health makes no Azure call.
No CORS, no authentication, no logging of question text."""
from contextlib import asynccontextmanager

from azure.core.exceptions import AzureError
from fastapi import FastAPI, HTTPException
from openai import OpenAIError
from pydantic import BaseModel, Field, field_validator

from . import data
from .answer import ask_det2
from .routing import get_aliases, pure_oos, route

MAX_QUESTION_CHARS = 500


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.data_ok = False
    app.state.data_error = None
    try:
        data.load()          # reads the local cache; downloads only if a cache file is missing
        get_aliases()
        app.state.data_ok = True
    except Exception as e:   # keep the service up; /ask answers 503
        app.state.data_error = type(e).__name__
    yield


app = FastAPI(title="Curelytics drug safety RAG", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(max_length=MAX_QUESTION_CHARS)

    @field_validator("question")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("question must not be empty")
        return v


class AskResponse(BaseModel):
    question: str
    route: str
    answer: str


def classify(q: str) -> str:
    r = route(q)
    return "pure_oos" if (r["status"] == "ok" and pure_oos(q)) else r["status"]


@app.get("/health")
def health():
    ok = bool(app.state.data_ok)
    return {"status": "ok" if ok else "degraded", "data_loaded": ok,
            "data_error": app.state.data_error}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    if not app.state.data_ok:
        raise HTTPException(status_code=503, detail="Data not loaded. Service unavailable.")
    q = req.question
    try:
        label = classify(q)          # local only
        answer = ask_det2(q, quiet=True)   # refusals are local; others embed via Azure OpenAI
    except (AzureError, OpenAIError):
        raise HTTPException(status_code=503,
                            detail="Azure dependency unavailable. Check az login and the endpoint.")
    return AskResponse(question=q, route=label, answer=answer)