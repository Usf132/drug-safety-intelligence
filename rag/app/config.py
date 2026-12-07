"""Central configuration. Non-secret values only (env vars or root .env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
RAG_DIR = ROOT_DIR / "rag"
CACHE_DIR = RAG_DIR / "cache"

# Optional root .env (git-ignored). Real environment variables win.
load_dotenv(ROOT_DIR / ".env", override=False)

AZURE_OPENAI_ENDPOINT = os.getenv(
    "AZURE_OPENAI_ENDPOINT", "https://aif-curelytics-2026.openai.azure.com")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21")
EMBED_DEPLOYMENT = os.getenv("EMBED_DEPLOYMENT", "text-embedding-3-small")
CHAT_DEPLOYMENT = os.getenv("CHAT_DEPLOYMENT", "gpt-4.1-mini")
ADLS_ACCOUNT = os.getenv("ADLS_ACCOUNT", "usfdata2026")
ADLS_FILESYSTEM = os.getenv("ADLS_FILESYSTEM", "drugsafetyplatform")

COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"

# Evaluation baseline: remote (read-only) and local cache copy
EVAL_REMOTE_DIR = "rag/evaluation/drug_labels_aoai"
EVAL_CACHE_DIR = CACHE_DIR / "evaluation" / "drug_labels_aoai"