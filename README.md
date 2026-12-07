# 💊 Drug-Safety Intelligence Platform (Curelytics)

Digital Egypt Pioneers Initiative (DEPI) graduation project.

From raw FDA adverse-event reports to clean, standardized drug-safety data, with a question-answering service on top.

> Disclaimer: This platform analyzes reported adverse events. It does not establish causation, provide medical advice, or replace professional pharmacovigilance.

## Overview

The platform works with public, anonymized data from FDA FAERS / openFDA, FDA drug labels and RxNorm. Its goal is an end-to-end pipeline that turns raw reports into a clean analytical dataset.

The component that exists in this repository today is the RAG question-answering service (folder rag/). It answers adverse-reaction questions for 8 drugs: acetaminophen, amoxicillin, atorvastatin, ibuprofen, lisinopril, metformin, omeprazole, sertraline.

The service builds every answer in code. No LLM-generated text reaches the user. Each answer has three parts:

1. FDA label: verbatim excerpts from adverse-reactions sections, with source section, set_id and label date.
2. FAERS observations: report counts and shares. These are co-occurrence in spontaneous reports, not incidence, risk or causation.
3. Analytical findings "In progress"

Every answer ends with "This is not medical advice."

## Architecture (implemented part)

```mermaid
flowchart LR
    subgraph ADLS["Azure Data Lake Storage Gen2 (usfdata2026 / drugsafetyplatform)"]
        G["gold: fact_drug_safety, dim_drug, drug_reaction_pairs"]
        R["rag: chunks, section map, embeddings metadata, FAISS index, evaluation baseline"]
    end
    subgraph API["RAG service (FastAPI, rag/app)"]
        L["Startup load + local cache"] --> RT["Routing and refusals"]
        RT --> TM["Reaction-term matching"]
        RT --> QE["Query embedding"]
        QE --> FS["FAISS search"]
        TM --> AB["Answer builder"]
        FS --> AB
        FA["FAERS lookup"] --> AB
    end
    OAI["Azure OpenAI: text-embedding-3-small"]
    C["Client: POST /ask, GET /health"]
    G --> L
    R --> L
    QE --> OAI
    C --> RT
    AB --> C
```

- Data is downloaded from ADLS once at startup and cached in rag/cache/. Authentication uses DefaultAzureCredential, so no keys are stored.
- Azure OpenAI is called only to embed a question that names a covered drug but no recognised reaction term. Refusals (unknown drug, no drug, dosing / interaction / pregnancy-type questions) are answered locally.
- The index build (chunking, embedding, FAISS) and the upstream data engineering happen outside this repository for now.

## Project status (as of 2026-12-07)

| Component | Folder | Status |
|:--|:--|:--|
| RAG service and API | rag/ | Implemented. 85 tests documented in rag/README.md (the Azure-backed ones need az login). |
| Data engineering (notebooks, SQL) | data-engineering/ | Placeholders. Upload in progress. |
| Machine learning | machine-learning/ | Placeholder. Not implemented. |
| Backend | rag/app/api.py | The live API. web/backend/main.py is an empty placeholder. |
| Frontend | web/frontend/ | Not implemented. |
| Documentation | docs/ | documentation.pdf and two diagrams present. Other assets pending upload. |

## Repository layout

```
.env.example            names and defaults of the 6 settings (no secrets)
requirements.txt        runtime dependencies (pinned)
requirements-dev.txt    runtime + test dependencies (pinned)
rag/                    RAG service: app/ (code), tests/, README.md
data-engineering/       ingestion, cleaning, transformation, SQL (placeholders)
machine-learning/       ML notebook (placeholder)
web/                    backend and frontend (placeholders)
docs/                   project documentation, diagrams
assets/                 images
```

## Quick start

Needs Python 3.11 and an Azure account with:
- role "Cognitive Services OpenAI User" on the Azure OpenAI resource aif-curelytics-2026
- read access to the ADLS account usfdata2026, filesystem drugsafetyplatform

Windows PowerShell (the full run is verified on Windows with Python 3.11.1):

```powershell
git clone https://github.com/Usf132/drug-safety-intelligence.git
Set-Location drug-safety-intelligence
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
az login
python -m rag.app.storage
python -m rag.app.data
python -m uvicorn rag.app.api:app --port 8000
```

Linux/macOS: use `source .venv/bin/activate` instead of the Activate line. Installing and importing the code is verified on Linux; the full run is not.

Then open http://127.0.0.1:8000/health and http://127.0.0.1:8000/docs. To run the tests:

```powershell
python -m pytest -q
```

Full setup, settings, API contract and known limitations are in [rag/README.md](rag/README.md).

## Configuration

Copy .env.example to .env to override defaults. Put only non-secret values there. .env is git-ignored.

| Variable | Default |
|:--|:--|
| AZURE_OPENAI_ENDPOINT | https://aif-curelytics-2026.openai.azure.com |
| AZURE_OPENAI_API_VERSION | 2024-10-21 |
| EMBED_DEPLOYMENT | text-embedding-3-small |
| CHAT_DEPLOYMENT | gpt-4.1-mini (not used by the current code) |
| ADLS_ACCOUNT | usfdata2026 |
| ADLS_FILESYSTEM | drugsafetyplatform |

## Known limitations

- Coverage is 8 drugs and adverse-reactions sections only. Dosing, interactions, contraindications, boxed warnings and pregnancy are refused or noted as unanswered.
- FAERS figures are co-occurrence only. They use the primary suspect drug.
- The API has no authentication and no CORS configuration, and there is no deployment setup yet.
- Section 3 of every answer (UC5/UC6) is a fixed "not available" line.

## Documentation

- [Project documentation (PDF)](docs/documentation.pdf): planning, literature review and requirements. It describes the original plan, which differs from the current implementation in places.
- [docs/README.md](docs/README.md): documentation index and timeline.
- [rag/README.md](rag/README.md): RAG service guide.

## Contributors

<table align="center">
  <tr>
    <td align="center"><a href="https://github.com/Usf132"><img src="https://github.com/Usf132.png" width="80" height="80" alt="Usf132" /><br /><sub><b>Usf132</b></sub></a></td>
    <td align="center"><a href="https://github.com/MariamAbdelaziz21"><img src="https://github.com/MariamAbdelaziz21.png" width="80" height="80" alt="MariamAbdelaziz21" /><br /><sub><b>MariamAbdelaziz21</b></sub></a></td>
    <td align="center"><a href="https://github.com/ran-da25"><img src="https://github.com/ran-da25.png" width="80" height="80" alt="ran-da25" /><br /><sub><b>ran-da25</b></sub></a></td>
    <td align="center"><a href="https://github.com/Abanob-Ayman"><img src="https://github.com/Abanob-Ayman.png" width="80" height="80" alt="Abanob-Ayman" /><br /><sub><b>Abanob-Ayman</b></sub></a></td>
    <td align="center"><a href="https://github.com/ohanna725"><img src="https://github.com/ohanna725.png" width="80" height="80" alt="ohanna725" /><br /><sub><b>ohanna725</b></sub></a></td>
  </tr>
</table>

## License

MIT. See [LICENSE](LICENSE).
