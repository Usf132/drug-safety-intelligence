# Curelytics drug safety RAG

Question answering over FDA label adverse-reactions sections and FAERS reports for 8 drugs:
acetaminophen, amoxicillin, atorvastatin, ibuprofen, lisinopril, metformin, omeprazole, sertraline.

The code writes the whole answer. No LLM-generated text reaches the user. An answer has three parts:

1. FDA label: verbatim excerpts from adverse-reactions sections, with source section, set_id and label date.
2. FAERS observations: report counts and shares. These are co-occurrence in spontaneous reports,
   not incidence, risk or causation.
3. UC5/UC6 analytical findings: currently always "No UC5/UC6 analytical output is available."

Every answer ends with "This is not medical advice."

Last checked against the repo state of 2026-12-06 (85 tests passing with Azure tests enabled).

## Project structure

```
drug-safety-intelligence/
  .env.example            names and default values of the 6 settings (no secrets)
  requirements.txt        runtime dependencies (pinned)
  requirements-dev.txt    runtime + test dependencies (pinned)
  rag/
    README.md
    app/
      config.py           settings from environment variables and optional root .env
      auth.py             one shared DefaultAzureCredential and the Azure OpenAI client
      storage.py          ADLS access: cached downloads, create-only uploads, evaluation baseline fetch
      data.py             loads labels, FAERS tables and the FAISS index into memory (once)
      routing.py          drug detection, unknown-drug and out-of-scope detection, term matching
      faers.py            FAERS lookup for one covered drug
      retrieval.py        query embedding (Azure OpenAI) + FAISS search with de-duplication
      answer.py           ask_det2: builds the full answer text
      api.py              FastAPI app: GET /health, POST /ask
    tests/
      test_routing.py     routing and refusal classification (18 tests)
      test_answers.py     answers compared with the saved baseline results_v2.json (42 tests)
      test_refusals.py    disclaimer on refusals and the exact v1 -> v2 diff (10 tests)
      test_api.py         HTTP behaviour via TestClient (15 tests)
    cache/                local copies of ADLS data (git-ignore it; see .gitignore)
```

`web/backend/main.py` is not used by this service.

Where Azure is used:

- Query embeddings (`text-embedding-3-small`) in `retrieval.py`. This is only needed for questions that
  name a covered drug and do not name a recognised reaction term.
- ADLS downloads, on first use of each data file.
- Refusals (unknown drug, no drug, dose/interaction/pregnancy-type questions) are answered locally.

The `CHAT_DEPLOYMENT` setting exists, but the current code makes no chat-model call.

## 1. Python environment (Windows PowerShell)

Verified with Python 3.11.1 and Windows PowerShell. Other Python versions are untested.

```powershell
Set-Location "<path to your clone of drug-safety-intelligence>"
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

The prompt must start with `(.venv)`. Without it, `python` is the system Python, and commands fail with
`No module named 'dotenv'` or `No module named pytest`. Check which interpreter is active:

```powershell
python -c "import sys, dotenv, pytest; print(sys.executable)"
```

The printed path must end with `.venv\Scripts\python.exe`. Activate the venv again in every new terminal.

## 2. Install dependencies

To run the API and the tests (recommended for development):

```powershell
pip install -r requirements-dev.txt
```

To run the API only, without pytest and httpx:

```powershell
pip install -r requirements.txt
```

`requirements.txt` pins exact versions. The versions of openai, pandas, numpy, faiss-cpu, fastapi,
uvicorn and pytest are the ones from the last verified run: openai 3.65.0, pandas 3.1.2, numpy 2.4.6,
faiss-cpu 1.16.1, fastapi 0.165.2, uvicorn 0.55.0, pytest 9.2.0. Re-run the tests after changing any pin.

FAISS on Windows: the package is `faiss-cpu`. In the verified run pip installed a prebuilt wheel
(`cp311`, `win_amd64`), so no compiler was needed. Other Python versions, architectures or platforms
are untested. The code uses CPU search only (`IndexFlatIP`, exact search over about 8.7K vectors).

## 3. Azure sign-in

The code uses `DefaultAzureCredential`. In local development it picks up your Azure CLI login. No keys
are used or stored.

```powershell
az login
az account show --query "{user:user.name, subscriptionId:id, sub:name}" -o json
```

Required subscription: "Azure for Students", ID `(omitted)`. A second
subscription with the same name exists (`(omitted)`) and is not used. If `az account show` reports the
wrong one, `az account set --subscription <id>` is the standard Azure CLI command to switch. It was not
needed in the verified setup.

Required access for the signed-in user:

- Role "Cognitive Services OpenAI User" on the Foundry resource `aif-curelytics-2026`.
- Read access to the ADLS account `usfdata2026`, filesystem `drugsafetyplatform`.

## 4. Settings

`.env.example` lists the 6 settings. `config.py` has the same defaults, so a `.env` file is optional.

| Variable | Default | Used by |
|---|---|---|
| AZURE_OPENAI_ENDPOINT | https://aif-curelytics-2026.openai.azure.com | embeddings |
| AZURE_OPENAI_API_VERSION | 2024-10-21 | embeddings |
| EMBED_DEPLOYMENT | text-embedding-3-small | embeddings (1536 dimensions, matches the FAISS index) |
| CHAT_DEPLOYMENT | gpt-4.1-mini | not used by the current code |
| ADLS_ACCOUNT | usfdata2026 | storage |
| ADLS_FILESYSTEM | drugsafetyplatform | storage |

To override a value, copy the template and edit it:

```powershell
Copy-Item .env.example .env
```

`config.py` reads `.env` from the repo root. Real environment variables take precedence over `.env`.
Put only non-secret values there. This README does not confirm that `.env` is covered by your ignore
rules, so check that before using version control.

## 5. Download the evaluation baseline

```powershell
python -m rag.app.storage
```

This lists `rag/` in ADLS and downloads 5 evaluation files to `rag/cache/evaluation/drug_labels_aoai/`,
checking each SHA-256 against its meta file:

- `meta.json`, `cases.json`, `results_v1.json` (baseline v1)
- `meta_v2.json`, `results_v2.json` (baseline v2, the active baseline used by the tests)

The command ends with `OK`. Existing local files are never overwritten. The tests fail at import with
`FileNotFoundError` if these files are missing.

The label, FAERS and index data are downloaded on first load, not by the command above:

```powershell
python -m rag.app.data
```

Expected output includes `chunks: 8696 | index vectors: 8696`, `sections: 951 | usable: 570`,
`n_reports matches Colab: True` and `OK`. The first run downloads the data files into `rag/cache/`
(for example the 51 MB FAISS index) and reads the 107 MB FAERS fact table into memory once to compute
`rag/cache/derived/n_reports.json`. Later runs use the cache.

## 6. Run the API

Run from the repo root with the venv active:

```powershell
python -m uvicorn rag.app.api:app --port 8000
```

Wait for `Application startup complete.` Data loads once at startup. Keep this terminal open.

- Health check: http://127.0.0.1:8000/health returns `status: ok`, `data_loaded: true`.
  It makes no Azure call.
- Swagger UI: http://127.0.0.1:8000/docs. This is the FastAPI default and has not been opened in this
  project. If it does not load, use the PowerShell calls below.

`POST /ask` takes `{"question": "..."}` (1 to 500 characters after trimming) and returns
`{"question", "route", "answer"}`. `route` is one of `ok`, `refuse_unknown_drug`, `no_drug`, `pure_oos`.
Invalid input returns 422. If the data did not load, or Azure is unreachable for a question that needs
an embedding, `/ask` returns 503. Refusals still work without Azure.

Verified smoke test from a second PowerShell window:

```powershell
Set-Location "<path to your clone of drug-safety-intelligence>"
Invoke-RestMethod http://127.0.0.1:8000/health | ConvertTo-Json
$b = @{ question = "Does lisinopril cause cough?" } | ConvertTo-Json
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType "application/json" -Body $b
$r.route
$r.answer
```

Stop the server with Ctrl+C.

## 7. Tests

The tests need the dev dependencies (`pip install -r requirements-dev.txt`, step 2).

Offline tests make no Azure OpenAI call. They still need the cache from step 5, which is downloaded from
ADLS if missing, so run `az login` first.

```powershell
python -m pytest -q
```

Verified result: 55 passed, 30 skipped.

Azure-gated tests embed queries through Azure OpenAI and need a valid `az login`:

```powershell
$env:RUN_AZURE_TESTS = "1"
python -m pytest -q
Remove-Item Env:RUN_AZURE_TESTS
```

Verified result: 85 passed. Run the three lines separately. Pasted on one line, `Remove-Item` fails
with a parameter error.

Baseline files are never edited. A deliberate change in answer text gets a new results file
(v1 -> v2 is the example) and a new meta file.

## Current limitations

- Managed identity is untested. Only a local Azure CLI login has been used. A deployed app would need
  its identity to hold "Cognitive Services OpenAI User" on `aif-curelytics-2026` and read access to ADLS.
- No deployment setup exists in this repo (no container or hosting configuration).
- No UC5/UC6 analytical outputs exist anywhere, so section 3 of every answer is a fixed "not available" line.
- Coverage is limited to 8 drugs. The label data holds adverse-reactions sections only. Questions about
  dosing, interactions, contraindications, boxed warnings or pregnancy are refused or noted as unanswered.
- Label tables are flattened in the source text, so column headings and markers can be missing. Generic
  questions return a table excerpt that can end mid-sentence.
- FAERS figures use the primary suspect drug and are co-occurrence only. Combination products are
  reported separately in a different unit.
- The API has no authentication, no CORS configuration and does not log question text.
- Data loads fully into memory at startup. Startup time and memory use have not been measured.
- The `gpt-4.1-mini` deployment is marked Legacy and its retirement date has not been checked. It is
  not used by the current code.
- The failure cleanup in `storage.upload_new_verified` has not been exercised against a real failure.
- Pins for packages not listed in the verified run (azure-identity, azure-core,
  azure-storage-file-datalake, pyarrow, pydantic, python-dotenv, httpx) come from a Linux install resolved
  on 2026-12-07. The full test suite has not been re-run with the pinned set. Run it once and update the
  "Last checked" line at the top.
