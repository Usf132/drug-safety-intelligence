<div align="center">

<img src="assets/cover.png" alt="Curelytics: Is Your Cure Truly Secure?" width="100%" />

# 💊 Curelytics | Drug Safety Intelligence Platform

### *Is Your Cure Truly Secure?*

An end-to-end drug-safety platform: a Bronze → Silver → Gold data lake built from FDA adverse-event data, a report-severity model, and a question-answering service whose final answers are written by code, not by an LLM.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white&labelColor=0B1F3A)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white&labelColor=0B1F3A)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white&labelColor=0B1F3A)
![FAISS](https://img.shields.io/badge/FAISS-0467DF?style=flat-square&logo=meta&logoColor=white&labelColor=0B1F3A)
![Azure](https://img.shields.io/badge/Microsoft_Azure-0078D4?style=flat-square&logo=microsoftazure&logoColor=white&labelColor=0B1F3A)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white&labelColor=0B1F3A)
![License](https://img.shields.io/badge/License-MIT-14B8A6?style=flat-square&labelColor=0B1F3A)

**Digital Egypt Pioneers Initiative (DEPI) · Graduation Project**

</div>

> [!IMPORTANT]
> **Disclaimer:** Curelytics analyzes *reported* adverse events. It does not establish causation, provide medical advice, or replace professional pharmacovigilance.

---

## 📖 About Curelytics

**Curelytics** analyzes public, anonymized data from **FDA FAERS / openFDA**, **FDA drug labels** and **RxNorm/RxNav** for eight ingredients: acetaminophen, amoxicillin, atorvastatin, ibuprofen, lisinopril, metformin, omeprazole and sertraline.

**The problem.** Adverse-event data is large, duplicated and inconsistently coded, label text is unstructured, and both are easy to over-interpret.

**The approach.** Three connected layers, each documented in its own folder:

| Layer | Role |
|:--|:--|
| 🧱 **Data Engineering** | Raw openFDA/RxNav data → validated Silver Parquet → Gold star-schema tables on Azure Data Lake Storage Gen2 |
| 🧪 **Machine Learning** | A model that ranks FAERS reports by likelihood of a severe outcome (death or hospitalization) |
| 🔎 **Deterministic RAG** | Retrieval of label text and FAERS counts; the answer text is assembled by code. No generative LLM writes it. |

**What sets it apart:** every statement in a RAG answer is traceable. Label text is quoted verbatim with its section, `set_id` and label date, and FAERS figures come directly from the Gold tables.

---

## ✨ Key Features

| Capability | Details | Docs |
|:--|:--|:--|
| 🛡️ Data pipeline | Ingestion, cleaning with data-quality reports and quarantine, deduplication, Gold dimensions and fact table | [`data-engineering/`](data-engineering/README.md) |
| 📄 FDA label information | Verbatim adverse-reactions excerpts with source citation | [`rag/`](rag/README.md) |
| 📊 Adverse-event analysis | FAERS report counts and shares per drug and reaction (primary suspect drug) | [`rag/`](rag/README.md) |
| 🤖 Question answering | `POST /ask` with drug routing, local refusals for out-of-scope questions, FAISS retrieval | [`rag/`](rag/README.md) |
| ⚖️ Severity scoring | `POST /predict` and `/predict/batch` return a risk score and low / medium / high tier | [`machine-learning/`](machine-learning/README.md) |
| 🗃️ SQL warehouse scripts | Azure SQL schema and ETL procedures (not verified against a live database) | [`data-engineering/`](data-engineering/README.md#sql-scripts) |

---

## 🏗️ System Architecture

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#0B1F3A','primaryTextColor':'#E6F7F5','primaryBorderColor':'#14B8A6','lineColor':'#2D8CFF','fontSize':'14px'}}}%%
flowchart LR
    SRC["openFDA events + labels<br/>RxNav"]:::navy --> ING["Ingestion<br/>Colab notebook"]:::navy
    subgraph ADLS["Azure Data Lake Storage Gen2"]
        B[("Bronze<br/>raw JSONL")]:::teal --> S[("Silver<br/>validated Parquet")]:::teal --> G[("Gold<br/>CSV star schema")]:::teal
        R[("rag/<br/>chunks, embeddings,<br/>FAISS index")]:::teal
    end
    ING --> B
    G --> ML["Severity API<br/>FastAPI"]:::blue
    G --> RAG["RAG API<br/>FastAPI"]:::blue
    R --> RAG
    RAG -. "embed question" .-> AOAI["Azure OpenAI<br/>embeddings"]:::navy
    WEB["Web application<br/>not yet in repository"]:::pending -.-> RAG
    WEB -.-> ML
    classDef navy fill:#0B1F3A,stroke:#14B8A6,color:#E6F7F5
    classDef teal fill:#0F4C5C,stroke:#14B8A6,color:#E6F7F5
    classDef blue fill:#12457A,stroke:#2D8CFF,color:#E6F7F5
    classDef pending fill:#0B1F3A,stroke:#2D8CFF,stroke-dasharray:5 5,color:#9FB3C8
```

| Stage | What happens |
|:--|:--|
| **Ingestion** | A Colab notebook pulls RxNav concepts, monthly openFDA events (from 2023) and drug labels for the eight ingredients into **Bronze**. |
| **Processing** | **Bronze → Silver:** cleaning with data dictionaries, DQ reports and quarantined records; Bronze is never modified. **Silver → Gold:** report deduplication, then patient, case, drug, reaction and fact tables plus a drug–reaction pairs dataset. |
| **Storage** | ADLS Gen2 holds all layers and the RAG artifacts. Azure SQL warehouse scripts (`dw`, `etl` schemas) are included. |
| **Machine learning** | The severity model is trained on Gold tables and served as a separate FastAPI service. |
| **RAG** | See the flow below. |
| **Application** | Two independent HTTP APIs live in this repository. |

### 🔎 RAG flow

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#0B1F3A','primaryTextColor':'#E6F7F5','primaryBorderColor':'#14B8A6','lineColor':'#2D8CFF','fontSize':'14px'}}}%%
flowchart LR
    Q["POST /ask"]:::navy --> RT{"Routing<br/>(local Python)"}:::blue
    RT -- "unknown drug, no drug,<br/>dosing / interaction / pregnancy" --> REF["Local refusal"]:::navy
    RT -- "covered drug" --> T{"Reaction term<br/>recognized?"}:::blue
    T -- "yes" --> M["Term match in<br/>label sections"]:::teal
    T -- "no" --> E["Embed question<br/>Azure OpenAI"]:::navy --> F["FAISS search<br/>IndexFlatIP"]:::teal
    M --> AB["Deterministic<br/>answer builder"]:::blue
    F --> AB
    FA["FAERS lookup<br/>Gold data"]:::teal --> AB
    AB --> OUT["Label excerpts + FAERS counts<br/>+ UC5/UC6 placeholder"]:::navy
    classDef navy fill:#0B1F3A,stroke:#14B8A6,color:#E6F7F5
    classDef teal fill:#0F4C5C,stroke:#14B8A6,color:#E6F7F5
    classDef blue fill:#12457A,stroke:#2D8CFF,color:#E6F7F5
```

- **Azure OpenAI generates embeddings only**, and only for questions that name a covered drug but no recognized reaction term. Refusals need no Azure call.
- **FAISS** does exact similarity search over normalized `text-embedding-3-small` vectors. Retrieval is restricted to the detected ingredient's single-ingredient, non-OTC label chunks.
- **Python** handles routing, term matching, de-duplication of identical texts and FAERS lookup.
- **The answer builder** concatenates verbatim excerpts and computed counts. A `CHAT_DEPLOYMENT` setting exists and the notebook has an optional LLM-answer experiment (appendix), but neither is used by the service.

---

## 🧰 Technology Stack

| Area | Technologies |
|:--|:--|
| 🧱 **Data Engineering** | Python, pandas, NumPy, PyArrow (Parquet), Google Colab; openFDA and RxNav APIs; T-SQL (Azure SQL) and MySQL-style scripts |
| 🧪 **Machine Learning** | scikit-learn `HistGradientBoostingClassifier` in a `Pipeline`, joblib |
| 🔎 **RAG** | Azure OpenAI `text-embedding-3-small`, FAISS (`faiss-cpu`), Python |
| ⚙️ **Backend & API** | FastAPI, Uvicorn, Pydantic, pytest, httpx |
| ☁️ **Cloud & Infrastructure** | Azure Data Lake Storage Gen2, Azure OpenAI, `DefaultAzureCredential` (no stored keys), Docker (severity service only) |

> **Outside the repository:** the team reports provisioning a Synapse workspace, a container registry and an App Service on Azure; `stored_procedures.sql` references a Synapse workspace identity. No deployment configuration for these exists in this repository.

---

## 📈 Results & Evaluation

> Figures below are read from repository artifacts (`severity_model_info.json`, saved notebook outputs, `rag/README.md`). **No result was reproduced by re-running code for this README.**

### 🗂️ Dataset Overview

| Item | Value | Evidence |
|:--|:--|:--|
| Ingredients | 8 | Ingestion notebook |
| FAERS window | Monthly files from 2023 | Ingestion notebook |
| Gold `dim_case` / `dim_patient` | 333,475 rows each | ML notebook output |
| Gold `dim_drug` | 5,632 rows | ML notebook output |
| Gold `fact_drug_safety` | 1,584,669 rows | ML notebook output |
| **ML modeling population** | **329,700 reports** (about 33% severe) | ML notebook output |

The modeling population is 3,775 reports smaller than `dim_case`. The saved notebook does not show the step that accounts for the difference, so its cause is undocumented.

### 🧪 ML Performance

**Task:** classify a FAERS report as severe (death or hospitalization) for triage. **Split:** chronological by receive date, 64% train / 16% validation / 20% test (65,940 reports, the most recent). The final model was refit on train + validation and evaluated once on the test set.

| ROC-AUC | PR-AUC | Recall | Precision | F1 | Accuracy |
|:-:|:-:|:-:|:-:|:-:|:-:|
| **0.830** | **0.709** | **0.852** | **0.522** | 0.647 | 0.70 |

*Test set, shipped threshold 0.4. Source: `severity_model_info.json`. Base rate of severe reports is about 33%.*

| Candidate (validation, threshold 0.4) | ROC-AUC | PR-AUC |
|:--|:-:|:-:|
| **HistGradientBoosting (tuned), shipped** | **0.844** | **0.727** |
| HistGradientBoosting (default) | 0.822 | 0.690 |
| Random Forest | 0.777 | 0.630 |
| Logistic Regression | 0.773 | 0.598 |

| Risk tier (score) | Share of test reports | Actual severe rate |
|:--|:-:|:-:|
| 🟢 Low (< 0.4) | 47% | 10% |
| 🟡 Medium (0.4 to < 0.7) | 32% | 39% |
| 🔴 High (≥ 0.7) | 21% | 71% |

Leakage control: outcome-revealing reaction terms (for example death, hospitalisation, cardiac arrest) are excluded, and the 150 reaction features are chosen from training reports only. The score is **not a calibrated probability** (`class_weight="balanced"`); use it for ranking and tiers. Details: [`machine-learning/README.md`](machine-learning/README.md).

### 🔎 RAG Implementation

The repository contains **no answer-quality metrics** for RAG. What is documented:

| Item | Status |
|:--|:--|
| Corpus and index | 8,696 chunks, 951 label sections (570 usable), exact `IndexFlatIP` search. 📋 *Reported in `rag/README.md`, not re-run.* |
| FAERS consistency | Per-drug report counts are compared with fixed expected values at load time (`rag/app/data.py`; e.g. ibuprofen 16,729, metformin 15,876, lisinopril 2,559). |
| Regression baseline | Answers compared with a saved baseline (`results_v2.json`, stored in ADLS and downloaded by `python -m rag.app.storage`). |

### ✅ Testing

| Type | Scope | Status |
|:--|:--|:--|
| **Offline tests** | Routing, refusals, API behavior, baseline comparison for non-Azure questions (`rag/tests/`) | 📋 55 passed, 30 skipped (reported) |
| **Azure integration tests** | Questions requiring query embeddings; enabled with `RUN_AZURE_TESTS=1` and `az login` | 📋 85 passed in total with these enabled (reported) |
| **ML validation** | Chronological validation/test evaluation inside the notebook; no automated tests | ✅ Outputs saved in notebook |
| **Data-pipeline validation** | DQ reports and read-back checks (Silver), validation against expected warehouse values (Gold ETL) | ✅ Implemented in notebooks; no automated tests |

📋 = reported by the authors, not re-run here. Tests need `az login` and the ADLS evaluation baseline, even the offline ones.

---

## 🖼️ Application Preview

The web application is built by the team but not yet uploaded, so no screenshots are included. The RAG API can be demonstrated today. The question below comes from the project's evaluation cases:

```http
POST /ask
{"question": "Does lisinopril cause cough?"}
```

```json
{"question": "Does lisinopril cause cough?", "route": "ok", "answer": "<three-part answer>"}
```

| Part | Content |
|:--|:--|
| 1. 📄 FDA label | Verbatim excerpts with source section, `set_id` and label date |
| 2. 📊 FAERS observations | Report counts and shares (co-occurrence) |
| 3. 🧬 Analytical findings (UC5/UC6) | Currently a fixed "not available" line |

Every answer ends with *"This is not medical advice."* `route` is `ok`, `refuse_unknown_drug`, `no_drug` or `pure_oos`. The severity API returns `severe_probability`, `predicted_severe`, `risk_tier`, `threshold` and `unseen_values`.

---

## 🗂️ Repository Structure

```
.
├── data-engineering/     Colab notebooks (ingestion, cleaning, Silver→Gold ETL) and SQL scripts
├── machine-learning/     Severity model, training notebook, FastAPI app, Dockerfile
├── rag/                  RAG service (app/), tests/, embedding and index build notebook
├── web/                  Placeholders for the web application (empty)
├── docs/                 Planning PDF, presentation, infographic, diagrams
├── assets/               cover.png
├── .env.example          Non-secret settings for the RAG service
├── requirements.txt      Pinned runtime dependencies (RAG service)
├── requirements-dev.txt  Runtime + pytest, httpx
└── LICENSE               MIT
```

| Component | Documentation |
|:--|:--|
| 🧱 Data engineering | [`data-engineering/README.md`](data-engineering/README.md) |
| 🧪 Machine learning | [`machine-learning/README.md`](machine-learning/README.md) |
| 🔎 RAG service | [`rag/README.md`](rag/README.md) |
| 🌐 Web | [`web/README.md`](web/README.md) · [backend](web/backend/README.md) · [frontend](web/frontend/README.md) |
| 📚 Project documents | [`docs/README.md`](docs/README.md) |

---

## 🚀 Getting Started

**Prerequisites**

- Python 3.11 (RAG service verified by the authors on Windows with 3.11.1; other versions untested)
- Azure CLI, plus an account with the *Cognitive Services OpenAI User* role on the Azure OpenAI resource and read access to the ADLS filesystem named in [`.env.example`](.env.example)
- Optional: Docker (severity service), Google Colab (data notebooks)

**RAG service** (from the repository root; full guide in [`rag/README.md`](rag/README.md))

```bash
pip install -r requirements-dev.txt
az login
python -m rag.app.storage     # download and verify the evaluation baseline
python -m rag.app.data        # download and load labels, FAERS data and the FAISS index
python -m uvicorn rag.app.api:app --port 8000
python -m pytest -q           # tests
```

Open `http://127.0.0.1:8000/health` and `/docs`.

**Severity service** (from `machine-learning/`; see [`machine-learning/README.md`](machine-learning/README.md))

```bash
pip install -r requirements.txt
uvicorn app:app --port 8000
```

**Data pipeline:** run the Colab notebooks in order `01` → `02` → `04` (`03_data_transformation.py` holds the Silver → Gold functions). See [`data-engineering/README.md`](data-engineering/README.md).

---

## ⚠️ Limitations & Disclaimer

**Analytical**

- FAERS data is voluntary, under-reported and partly duplicated. Counts show **co-occurrence in reports, not incidence, risk or causation**.
- FAERS figures use the primary suspect drug; combination products are counted separately.
- The severity score ranks reports; it is not a calibrated probability, not clinical advice, and reflects reporting patterns that drift over time.

**Technical**

- Eight drugs only. RAG covers label adverse-reactions sections; dosing, interactions, contraindications, boxed warnings and pregnancy are refused or noted as unanswered.
- Label tables are flattened in the source text, so some excerpts lack headings or end mid-sentence.
- UC5/UC6 analytical findings do not exist yet.
- Neither API has authentication; the RAG service has no CORS setup or deployment configuration.
- The web application is not yet in this repository. Notebooks are Colab-specific, and SQL scripts were not verified against a live database.
- [`docs/documentation.pdf`](docs/documentation.pdf) describes the original plan, which differs from the implementation in places.

> Outputs are informational and are **not medical advice**.

---

## 👥 Team & Contributions

| | Member | Role | Contributions |
|:-:|:--|:--|:--|
| <img src="https://github.com/Usf132.png" width="48" alt="Usf132" /> | [**Youssef Asaad Saad**](https://github.com/Usf132) | Team Leader · AI Engineer | Repository structure, documentation, diagrams and pinned requirements; RAG service code and tests, including the code-written-answers design decision; T-SQL warehouse DDL and ML README consolidation; Azure infrastructure; Bronze → Silver cleaning and the RAG corpus and index build |
| <img src="https://github.com/MariamAbdelaziz21.png" width="48" alt="MariamAbdelaziz21" /> | [**Mariam Abdelaziz**](https://github.com/MariamAbdelaziz21) | ML Engineer · Data Collection | Ingestion notebook (openFDA events, labels, RxNav → Bronze); severity model notebook, trained model and metadata, FastAPI app, Dockerfile |
| <img src="https://github.com/ohanna725.png" width="48" alt="ohanna725" /> | [**Olivia Hanna**](https://github.com/ohanna725) | Data Engineer · ETL & Warehouse | Relational ERD and early warehouse diagram; `database_schema.sql` and `stored_procedures.sql`; `03_data_transformation.py` and `04_etl_pipeline` notebook |
| <img src="https://github.com/ran-da25.png" width="48" alt="ran-da25" /> | [**Randa Gomaa**](https://github.com/ran-da25) | Data Engineer · Backend | Final data warehouse architecture diagram; backend of the web layer that calls the RAG and ML services |
| <img src="https://github.com/Abanob-Ayman.png" width="48" alt="Abanob-Ayman" /> | [**Abanoub Ayman**](https://github.com/Abanob-Ayman) | Frontend Developer · Planning | Requirements chapters of the original documentation; frontend of the dashboard and website interface |

Original documentation sections are attributed per member in [`docs/README.md`](docs/README.md).

---

## 📄 License

Released under the **MIT License**. See [LICENSE](LICENSE).