<div align="center">

# 🧠 Curelytics Drug Safety RAG

### Retrieval-Augmented Question Answering

*Evidence-grounded answers over FDA drug-label adverse-reaction sections and FAERS spontaneous reports.*

**Drug Safety Intelligence Platform · Curelytics**

![Coverage](https://img.shields.io/badge/coverage-8%20drugs-blue?style=flat-square)
![API](https://img.shields.io/badge/API-FastAPI-009688?style=flat-square)
![Retrieval](https://img.shields.io/badge/retrieval-FAISS-orange?style=flat-square)
![Tests](https://img.shields.io/badge/tests-85%20passing-brightgreen?style=flat-square)

[Overview](#-overview) · [Architecture](#-how-it-works) · [Structure](#-project-structure) · [Setup](#-setup) · [API](#-run-the-api) · [Testing](#-testing) · [Limitations](#-limitations--responsible-use)

</div>

> [!IMPORTANT]
> **Medical-safety disclaimer:** This service provides source-grounded information from FDA drug labels and FAERS reports. FAERS counts describe spontaneous-report co-occurrence; they are not incidence rates, proof of risk, or evidence of causation. Every answer ends with **“This is not medical advice.”** The service does not diagnose, recommend treatment, or replace professional pharmacovigilance.

---

## 🎯 Overview

Curelytics RAG is a retrieval-backed question-answering service over two data sources: FDA drug-label **adverse-reactions** sections and FDA **FAERS** reports. It currently covers eight ingredients:

| Covered ingredients |
|:--------------------|
| Acetaminophen · Amoxicillin · Atorvastatin · Ibuprofen |
| Lisinopril · Metformin · Omeprazole · Sertraline |

The implementation is intentionally evidence-first: **the application code writes the complete answer**. Retrieved source text and computed FAERS statistics are assembled into a deterministic response; no LLM-generated chat text is sent to the user.

### What an answer contains

| Part | Content | Interpretation |
|:-----|:--------|:---------------|
| **1. FDA label evidence** | Verbatim excerpts from adverse-reactions sections, with source section, `set_id`, and label date. | Quoted label content, not a generated summary. |
| **2. FAERS observations** | Report counts and shares for the selected drug and reaction context. | Descriptive co-occurrence in spontaneous reports, not incidence, risk, or causation. |
| **3. UC5/UC6 analytical findings** | A fixed message: `No UC5/UC6 analytical output is available.` | No UC5/UC6 output is currently connected to this answer. |

Every answer—including refusal responses—ends with **“This is not medical advice.”**

**Implementation status:** The repository state was last checked on 6 December 2026. At that check, 85 tests passed with Azure-gated tests enabled. See [Testing](#-testing) and [Current verification notes](#current-verification-notes).

---

## 🔄 How It Works

```mermaid
flowchart TD
    A["User question"] --> B["Routing & scope checks"]
    B --> C{"Covered drug and in-scope?"}
    C -->|No| D["Local refusal / scope response"]
    C -->|Yes| E["Recognize reaction terms"]
    E --> F{"Embedding retrieval needed?"}
    F -->|No| G["Local term matching"]
    F -->|Yes| H["Azure OpenAI query embedding"]
    H --> I["FAISS similarity search"]
    I --> J["De-duplicate retrieved chunks"]
    G --> K["FDA label excerpts + FAERS lookup"]
    J --> K
    K --> L["Deterministic answer assembly"]
    D --> M["Append safety disclaimer"]
    L --> M
    M --> N["POST /ask response"]
```

### Retrieval and response design

- **Routing first:** the service detects covered drugs, recognized reaction terms, unknown drugs, and out-of-scope questions before attempting retrieval.
- **Embedding retrieval when needed:** `text-embedding-3-small` is called only for questions that name a covered drug but do not name a recognized reaction term.
- **FAISS search:** the query vector is searched against the local FAISS index, followed by result de-duplication.
- **Deterministic answer construction:** `answer.py` combines verbatim FDA label excerpts and computed FAERS observations into the final response.
- **Local refusals:** unknown-drug, no-drug, dose, interaction, and pregnancy-type requests are handled without an Azure OpenAI embedding call.

> [!NOTE]
> Azure OpenAI is used for **query embeddings only** in the current implementation. `CHAT_DEPLOYMENT` is configured, but the code makes no chat-model call. The RAG service does not generate free-form answers with an LLM.

---

## 🧱 Project Structure

```text
drug-safety-intelligence/
├── .env.example                 # Six settings and defaults; no secrets
├── requirements.txt             # Pinned runtime dependencies
├── requirements-dev.txt         # Runtime + test dependencies
└── rag/
    ├── README.md
    ├── app/
    │   ├── config.py            # Environment settings and optional root .env
    │   ├── auth.py              # Shared DefaultAzureCredential and Azure OpenAI client
    │   ├── storage.py           # ADLS access, cached downloads, create-only uploads, baseline fetch
    │   ├── data.py              # Loads label, FAERS, and FAISS data into memory once
    │   ├── routing.py           # Drug detection, scope checks, and term matching
    │   ├── faers.py             # FAERS lookup for one covered drug
    │   ├── retrieval.py         # Query embeddings, FAISS search, and de-duplication
    │   ├── answer.py            # Builds the complete answer text
    │   └── api.py               # FastAPI: GET /health and POST /ask
    ├── tests/
    │   ├── test_routing.py     # Routing and refusal classification (18 tests)
    │   ├── test_answers.py     # Answer regression against results_v2.json (42 tests)
    │   ├── test_refusals.py    # Disclaimer and v1 → v2 refusal regression (10 tests)
    │   └── test_api.py         # HTTP behavior via TestClient (15 tests)
    └── cache/                  # Local ADLS data copies; keep Git-ignored
```

`web/backend/main.py` is **not** used by this RAG service.

---

## ☁️ Azure Services & Settings

### Where Azure is used

| Service / resource | Purpose | When accessed |
|:-------------------|:--------|:--------------|
| Azure OpenAI embedding deployment | Creates query embeddings with `text-embedding-3-small`. | Only for covered-drug questions without a recognized reaction term. |
| Azure Data Lake Storage (ADLS) | Stores label, FAERS, FAISS index, and evaluation-baseline files. | Files are downloaded on first use and cached locally. |
| Azure CLI / `DefaultAzureCredential` | Authenticates local development without storing keys. | During Azure resource access. |

### Settings

`.env.example` lists six settings. `config.py` supplies the same defaults, so a root `.env` file is optional.

| Variable | Default | Used by |
|:---------|:--------|:-------|
| `AZURE_OPENAI_ENDPOINT` | `https://aif-curelytics-2026.openai.azure.com` | Query embeddings |
| `AZURE_OPENAI_API_VERSION` | `2024-10-21` | Query embeddings |
| `EMBED_DEPLOYMENT` | `text-embedding-3-small` | 1536-dimensional query embeddings; matches the FAISS index |
| `CHAT_DEPLOYMENT` | `gpt-4.1-mini` | Not used by the current code |
| `ADLS_ACCOUNT` | `usfdata2026` | Storage |
| `ADLS_FILESYSTEM` | `drugsafetyplatform` | Storage filesystem |

To create a local settings file:

```powershell
Copy-Item .env.example .env
```

`config.py` reads `.env` from the repository root. Environment variables take precedence over `.env` values. Put only non-secret configuration values in the file. **Check that `.env` is covered by `.gitignore` before committing**; the repository configuration was not confirmed by this documentation review.

### Azure sign-in and access

The application uses `DefaultAzureCredential`. In local development, it uses the authenticated Azure CLI session; no access keys are stored in the project.

```powershell
az login
az account show --query "{user:user.name, subscriptionId:id, sub:name}" -o json
```

The verified setup used the **Azure for Students** subscription. If the CLI selects a different subscription, switch to the intended one:

```powershell
az account set --subscription <subscription-id>
```

Required permissions for the signed-in identity:

- **Cognitive Services OpenAI User** on Foundry resource `aif-curelytics-2026`.
- Read access to ADLS account `usfdata2026`, filesystem `drugsafetyplatform`.

Do not put subscription identifiers, credentials, or secrets in this README or in committed configuration files.

---

## ⚙️ Setup

### 1. Create and activate a Python environment

The verified local setup used **Python 3.11.1** and Windows PowerShell. Other Python versions and platforms are untested.

```powershell
Set-Location "<path to your clone of drug-safety-intelligence>"
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Confirm that the virtual environment is active and that the expected packages are available:

```powershell
python -c "import sys, dotenv, pytest; print(sys.executable)"
```

The interpreter path should end with `.venv\Scripts\python.exe`. Activate the environment again in every new terminal. If it is not active, commands may use the system Python and fail with errors such as `No module named 'dotenv'` or `No module named 'pytest'`.

### 2. Install dependencies

For development and testing:

```powershell
pip install -r requirements-dev.txt
```

For API runtime only:

```powershell
pip install -r requirements.txt
```

The dependency files pin package versions. The last verified run reported these versions:

| Package | Version |
|:--------|:--------|
| `openai` | `3.65.0` |
| `pandas` | `3.1.2` |
| `numpy` | `2.4.6` |
| `faiss-cpu` | `1.16.1` |
| `fastapi` | `0.165.2` |
| `uvicorn` | `0.55.0` |
| `pytest` | `9.2.0` |

Re-run the test suite after changing dependency pins.

**FAISS on Windows:** the dependency is `faiss-cpu`. The verified Python 3.11 Windows x64 installation used a prebuilt wheel (`cp311`, `win_amd64`), so no compiler was needed. Other Python versions, CPU architectures, and platforms have not been verified. The implementation uses CPU-only `IndexFlatIP` exact search over approximately 8.7K vectors.

### 3. Sign in to Azure

Complete the [Azure sign-in](#azure-sign-in-and-access) steps before downloading protected data or running Azure-gated tests.

---

## 📦 Load Data & Evaluation Baseline

### 1. Download the evaluation baseline

Run from the repository root with the virtual environment active:

```powershell
python -m rag.app.storage
```

The command lists `rag/` in ADLS and downloads five evaluation files to `rag/cache/evaluation/drug_labels_aoai/`, validating each file's SHA-256 against its metadata file.

| File | Purpose |
|:-----|:--------|
| `meta.json` | Baseline v1 metadata |
| `cases.json` | Evaluation cases |
| `results_v1.json` | Baseline v1 answers |
| `meta_v2.json` | Baseline v2 metadata |
| `results_v2.json` | Active baseline used by the tests |

The command should finish with `OK`. Existing local files are not overwritten. Tests fail during import with `FileNotFoundError` if required baseline files are missing.

### 2. Load labels, FAERS data, and the FAISS index

```powershell
python -m rag.app.data
```

The last verified output included:

```text
chunks: 8696 | index vectors: 8696
sections: 951 | usable: 570
n_reports matches Colab: True
OK
```

On first load, the application downloads the source data into `rag/cache/`. This includes an approximately 51 MB FAISS index. It also reads an approximately 107 MB FAERS fact table into memory once to calculate `rag/cache/derived/n_reports.json`. Later executions reuse the local cache.

---

## 🚀 Run the API

Start the service from the repository root with the virtual environment active:

```powershell
python -m uvicorn rag.app.api:app --port 8000
```

Wait for `Application startup complete.` Data is loaded once during startup. Keep this terminal open while using the API.

### Available endpoints

| Method | Endpoint | Purpose |
|:------:|:---------|:--------|
| `GET` | `/health` | Service and data-load health check |
| `POST` | `/ask` | Ask a drug-safety question |
| `GET` | `/docs` | FastAPI's generated Swagger UI |

Health check: <http://127.0.0.1:8000/health>

Expected successful response indicates `status: ok` and `data_loaded: true`. The health check does not call Azure.

Swagger UI: <http://127.0.0.1:8000/docs>. This is the FastAPI default interface; it had not been opened during the documented project verification. Use the PowerShell request below if needed.

### `POST /ask` contract

Request body:

```json
{
  "question": "Does lisinopril cause cough?"
}
```

The `question` must contain 1–500 characters after trimming.

Response shape:

```json
{
  "question": "Does lisinopril cause cough?",
  "route": "ok",
  "answer": "..."
}
```

`route` is one of:

| Route | Meaning |
|:------|:--------|
| `ok` | Question accepted for the normal answer workflow |
| `refuse_unknown_drug` | Drug is not in the supported coverage |
| `no_drug` | No supported drug was identified |
| `pure_oos` | Request is outside the service's supported scope |

### HTTP behavior

| Status | Behavior |
|:------:|:---------|
| `200` | Request processed; inspect `route` to distinguish normal answers and refusals. |
| `422` | Invalid request input, including an empty or out-of-range question. |
| `503` | Data did not load, or Azure is unavailable for a request requiring an embedding. |

Refusal paths are local and can still work when Azure is unavailable.

### Smoke test from a second PowerShell window

```powershell
Set-Location "<path to your clone of drug-safety-intelligence>"
Invoke-RestMethod http://127.0.0.1:8000/health | ConvertTo-Json
$b = @{ question = "Does lisinopril cause cough?" } | ConvertTo-Json
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType "application/json" -Body $b
$r.route
$r.answer
```

Stop the API with **Ctrl+C** in the server terminal.

---

## 🧪 Testing

Install the development dependencies first (`pip install -r requirements-dev.txt`). Tests use the downloaded cache from the previous section. Offline tests make no Azure OpenAI embedding calls, but the required cache must exist; sign in with `az login` first so missing files can be downloaded from ADLS.

### Offline test suite

```powershell
python -m pytest -q
```

Last recorded result: **55 passed, 30 skipped**.

### Azure-gated test suite

These tests create query embeddings through Azure OpenAI and require a valid Azure CLI login and the required resource permissions.

Run the following commands **separately**:

```powershell
$env:RUN_AZURE_TESTS = "1"
python -m pytest -q
Remove-Item Env:RUN_AZURE_TESTS
```

Last recorded result: **85 passed**. Do not paste all three lines as one command; the environment-variable cleanup command can fail when executed as part of a single pasted line.

### Regression-baseline policy

Baseline files are treated as immutable test references. When answer text changes intentionally, create a new results file and matching metadata file rather than editing the existing baseline in place. The existing v1 → v2 pair demonstrates this process.

---

## ⚠️ Limitations & Responsible Use

- **Limited coverage:** only the eight listed drugs are covered. FDA label content is limited to adverse-reactions sections.
- **Out-of-scope questions:** dosing, interactions, contraindications, boxed warnings, and pregnancy-related questions are refused or identified as unanswered.
- **No UC5/UC6 results:** no UC5/UC6 analytical output is currently available; the answer's third section is a fixed unavailability message.
- **FAERS interpretation:** report counts use the primary suspect drug and describe co-occurrence only. They are not incidence rates, risk estimates, or causal evidence. Combination products are reported separately using a different unit.
- **Label formatting:** source label tables are flattened. Column headings and markers may be missing, and generic questions may return excerpts that end mid-sentence.
- **No clinical decision support:** do not use the service for diagnosis, treatment selection, or individual patient decisions. Expert review is required for pharmacovigilance interpretation.
- **No API authentication:** the API currently has no authentication or CORS configuration. Do not expose it publicly without an appropriate security design.
- **Question logging:** the current API does not log question text.
- **Memory footprint:** source data is loaded into memory at startup. Startup time and memory use have not been measured.
- **Managed identity:** only local Azure CLI authentication has been verified. A deployed workload would need an identity with Cognitive Services OpenAI User on `aif-curelytics-2026` and read access to the ADLS filesystem.
- **Deployment:** this repository has no container or hosting configuration for this service.
- **Legacy chat deployment setting:** `gpt-4.1-mini` is marked Legacy, and its retirement date has not been checked. It is not called by the current code.
- **Upload failure cleanup:** the failure cleanup path in `storage.upload_new_verified` has not been exercised against a real failure.

### Current verification notes

The README's original verification note recorded 85 passing tests with Azure tests enabled against the repository state of **6 December 2026**. It also recorded that pins for `azure-identity`, `azure-core`, `azure-storage-file-datalake`, `pyarrow`, `pydantic`, `python-dotenv`, and `httpx` were resolved from a Linux install on **7 December 2026**, and that the full test suite had not yet been re-run with that complete pinned set. Re-run the complete suite with the committed pins and update this note when new verified results are available.

---

<div align="center">

<sub>Evidence-grounded retrieval · Public FDA sources · FAERS observations are descriptive, not causal · Every answer ends with “This is not medical advice.”</sub>

</div>
