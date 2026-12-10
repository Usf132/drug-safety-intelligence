
<div align="center">

<img src="assets/cover.png" alt="Curelytics: Is Your Cure Truly Secure?" width="100%" />

# 💊 Curelytics | Drug Safety Intelligence Platform

### *Is Your Cure Truly Secure?*

From raw FDA adverse-event reports to a clean, analysis-ready data lake, a report-severity model, and a question-answering service that never lets an LLM write the answer.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![FAISS](https://img.shields.io/badge/FAISS-0467DF?style=flat-square&logo=meta&logoColor=white)
![Microsoft Azure](https://img.shields.io/badge/Microsoft_Azure-0078D4?style=flat-square&logo=microsoftazure&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

**Digital Egypt Pioneers Initiative (DEPI) · Graduation Project**

</div>

> [!IMPORTANT]
> **Disclaimer:** This platform analyzes *reported* adverse events. It does not establish causation, provide medical advice, or replace professional pharmacovigilance.


---

## 📖 About the Project

**Curelytics** analyzes public, anonymized drug-safety data from **FDA FAERS / openFDA**, **FDA drug labels** and **RxNorm/RxNav** for eight widely used ingredients: acetaminophen, amoxicillin, atorvastatin, ibuprofen, lisinopril, metformin, omeprazole and sertraline.

**The problem.** Adverse-event data is large, noisy and spread across sources. FAERS reports are duplicated and inconsistently coded, label text is unstructured, and neither is easy to query. Answers drawn from them are easily over-interpreted.

**The approach.**

- 🗄️ **Layered data lake.** Raw openFDA/RxNav data is cleaned and modeled in a Bronze → Silver → Gold lakehouse on Azure Data Lake Storage Gen2.
- 🔍 **Code-built answers.** The RAG service retrieves label text and FAERS counts, and *the code* composes the answer. No LLM-generated text reaches the user, and every figure comes straight from the data.
- ⚠️ **Honest framing.** FAERS numbers are presented as reporting co-occurrence, never as incidence, risk or causation.

---

## ✨ Key Features

| Area | What is implemented | Where |
|:--|:--|:--|
| 🛡️ **Drug safety data pipeline** | Ingestion, validated Silver Parquet with data-quality reports and quarantine, Gold star-schema tables | [`data-engineering/`](data-engineering/README.md) |
| 📄 **FDA label information** | Verbatim excerpts from adverse-reactions sections with section, `set_id` and label date | [`rag/`](rag/README.md) |
| 📊 **Adverse-event analysis** | FAERS report counts and shares per drug and reaction (primary suspect drug) | [`rag/`](rag/README.md) |
| 🤖 **RAG question answering** | `POST /ask` with routing, refusals for out-of-scope questions, FAISS retrieval | [`rag/`](rag/README.md) |
| 🧪 **Report severity scoring** | Model that ranks reports by likelihood of death or hospitalization, served by `POST /predict` | [`machine-learning/`](machine-learning/README.md) |
| 🗃️ **SQL warehouse scripts** | Azure SQL schema and ETL procedures (deployment not verified) | [`data-engineering/sql/`](data-engineering/README.md#sql-scripts) |

> **Not implemented:** web backend and frontend ([`web/`](web/README.md) is empty), UC5/UC6 analytical findings (answers contain a fixed "not available" line), and the dashboard and PRR/ROR signal detection described in the original plan.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A["openFDA events<br/>openFDA labels<br/>RxNav"] --> B["Ingestion<br/>(Colab notebook)"]
    subgraph L["Azure Data Lake Storage Gen2"]
        direction LR
        C[("Bronze<br/>JSONL")] --> D[("Silver<br/>Parquet")] --> E[("Gold<br/>CSV star schema")]
        R[("rag/<br/>chunks, embeddings,<br/>FAISS index")]
    end
    B --> C
    E --> M["Severity model<br/>FastAPI service"]
    E --> G["RAG service<br/>FastAPI"]
    R --> G
    G -. "query embedding" .-> O["Azure OpenAI<br/>text-embedding-3-small"]
    M --> U["API clients"]
    G --> U
```

**Workflow**

| Stage | What happens |
|:--|:--|
| 1. Ingestion | Colab notebook extracts RxNav concepts, monthly openFDA adverse events (from 2023) and drug labels for the eight ingredients into Bronze. |
| 2. Processing | Cleaning to Silver Parquet with data dictionaries, DQ reports and quarantined records; Silver → Gold transformation deduplicates reports and builds patient, case, drug, reaction and fact tables. |
| 3. Storage | ADLS Gen2 holds all layers plus the RAG artifacts. Azure SQL scripts for a warehouse (`dw`, `etl` schemas) are included. |
| 4. Machine learning | A gradient-boosting classifier is trained on the Gold tables and served as a FastAPI service. |
| 5. RAG | Label text is chunked and embedded, and the vectors are indexed in FAISS. At query time questions are routed, matched to label sections and FAERS counts, and answered by a deterministic builder. |
| 6. Application | Two independent HTTP services (RAG, severity). A web UI is not yet built. |

---

## 🧰 Technology Stack

**🧱 Data Engineering**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![Google Colab](https://img.shields.io/badge/Google_Colab-F9AB00?style=flat-square&logo=googlecolab&logoColor=white)
![Parquet](https://img.shields.io/badge/Parquet_(PyArrow)-50ABF1?style=flat-square&logo=apacheparquet&logoColor=white)

Sources: openFDA (events, labels), RxNav. SQL: T-SQL (Azure SQL) and MySQL-style scripts.

**🧪 Machine Learning**

![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)

`HistGradientBoostingClassifier` in a scikit-learn `Pipeline`, saved with joblib.

**🔎 Retrieval-Augmented Generation**

![FAISS](https://img.shields.io/badge/FAISS-0467DF?style=flat-square&logo=meta&logoColor=white)
![Azure OpenAI](https://img.shields.io/badge/Azure_OpenAI-0078D4?style=flat-square&logo=microsoftazure&logoColor=white)

`text-embedding-3-small` embeddings, exact `IndexFlatIP` search, deterministic answer builder.

**⚙️ Backend & API**

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white)
![Uvicorn](https://img.shields.io/badge/Uvicorn-499848?style=flat-square&logo=gunicorn&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)

**☁️ Cloud & Infrastructure**

![Microsoft Azure](https://img.shields.io/badge/Azure_Data_Lake_Gen2-0078D4?style=flat-square&logo=microsoftazure&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

Authentication via `DefaultAzureCredential` (no stored keys). Docker is provided for the severity service only.

---

## 📈 Results & Evaluation

### 🗂️ Dataset overview

| Item | Value | Source |
|:--|:--|:--|
| Ingredients covered | 8 | `data-engineering/` |
| FAERS window | Monthly files from 2023 | `01_data_ingestion.ipynb` |
| Cases in Gold `dim_case` | 333,475 | ML notebook output |
| Drugs in Gold `dim_drug` | 5,632 | ML notebook output |
| `fact_drug_safety` rows | 1,584,669 | ML notebook output |
| Reports used for modeling | 329,700 (about 33% severe) | ML notebook output |

### 🧪 Machine learning: report severity

Target: death or hospitalization. Chronological split: 64% train / 16% validation / 20% test (65,940 reports). Final model refit on train + validation.

| ROC-AUC | PR-AUC | Recall | Precision | F1 | Accuracy |
|:-:|:-:|:-:|:-:|:-:|:-:|
| 0.8297 | 0.7089 | 0.8516 | 0.5222 | 0.6474 | 0.70 |

*Held-out test set at the shipped threshold of 0.4, from `severity_model_info.json`. About 33% of reports are severe, so the base rate is 0.33.*

| Risk tier | Share of test reports | Actual severe rate |
|:--|:-:|:-:|
| Low (< 0.4) | 47% | 10% |
| Medium (0.4 to < 0.7) | 32% | 39% |
| High (≥ 0.7) | 21% | 71% |

The score comes from a class-weighted model and is **not a calibrated probability**. Use it for ranking and tiers. Details: [`machine-learning/README.md`](machine-learning/README.md).

### 🔎 RAG

The repository contains no accuracy or relevance metrics for RAG answers. Verifiable facts:

| Item | Status |
|:--|:--|
| Answer generation | Deterministic; label excerpts verbatim, FAERS figures from Gold data |
| Index | `IndexFlatIP` over normalized embeddings; the documented load check reports 8,696 chunks and 951 label sections (570 usable). *Not re-run for this README.* |
| Per-drug FAERS report counts | Checked against fixed expected values in `rag/app/data.py` |
| Regression baseline | Answers compared with a saved baseline (`results_v2.json`, stored in ADLS) |

### ✅ Testing status

| Suite | Result documented in [`rag/README.md`](rag/README.md) |
|:--|:--|
| Offline tests | 55 passed, 30 skipped |
| With `RUN_AZURE_TESTS=1` | 85 passed |

These results were reported by the authors and **not re-run** for this README. The tests need `az login` and the ADLS evaluation baseline. The severity service and the data-engineering notebooks have no automated tests.

---

## 🖼️ Application Preview

There are no application screenshots and no public deployment: the web frontend and backend are not implemented, and the services run locally.

**RAG service example.** Question taken from the project's evaluation cases (`rag/notebooks/drug_safety_rag.ipynb`):

```http
POST /ask
Content-Type: application/json

{"question": "Does lisinopril cause cough?"}
```

```json
{"question": "Does lisinopril cause cough?", "route": "ok", "answer": "<three-part answer>"}
```

Every answer has three parts:

1. 📄 **FDA label:** verbatim excerpts with source section, `set_id` and label date.
2. 📊 **FAERS observations:** report counts and shares (co-occurrence, not risk).
3. 🧬 **Analytical findings (UC5/UC6):** currently a fixed "not available" line.

Every answer ends with *"This is not medical advice."* Questions about an unknown drug, no drug, or dosing, interactions or pregnancy are refused locally (`route` = `refuse_unknown_drug`, `no_drug` or `pure_oos`).

**Severity service.** `POST /predict` returns `severe_probability`, `predicted_severe`, `risk_tier`, `threshold` and `unseen_values`. See [`machine-learning/README.md`](machine-learning/README.md#api-reference).

---

## 🗂️ Repository Structure

```
.
├── data-engineering/     Ingestion, cleaning, Silver→Gold notebooks, SQL scripts
├── machine-learning/     Severity model, notebook, FastAPI app, Dockerfile
├── rag/                  RAG service (app/), tests/, build notebook
├── web/                  Backend and frontend placeholders (empty)
├── docs/                 Planning PDF, presentation, infographic, diagrams
├── assets/               cover.png
├── .env.example          Non-secret settings for the RAG service
├── requirements.txt      Pinned runtime dependencies (RAG)
├── requirements-dev.txt  Runtime + pytest, httpx
└── LICENSE               MIT
```

| Component | Documentation |
|:--|:--|
| 🧱 Data engineering | [`data-engineering/README.md`](data-engineering/README.md) |
| 🧪 Machine learning | [`machine-learning/README.md`](machine-learning/README.md) |
| 🔎 RAG service | [`rag/README.md`](rag/README.md) |
| 🌐 Web | [`web/README.md`](web/README.md) · [backend](web/backend/README.md) · [frontend](web/frontend/README.md) |
| 📚 Docs | [`docs/README.md`](docs/README.md) |

---

## 🚀 Getting Started

**Prerequisites**

- Python 3.11 (the version the RAG service was verified with)
- Azure CLI and an Azure account with access to the configured Azure OpenAI resource and ADLS filesystem. Both are set in [`.env.example`](.env.example); the account needs the *Cognitive Services OpenAI User* role and read access to the filesystem.
- Optional: Docker for the severity service
- Optional: Google Colab for the data-engineering notebooks

**RAG service** (from the repository root; full guide in [`rag/README.md`](rag/README.md))

```bash
pip install -r requirements-dev.txt
az login
python -m rag.app.storage
python -m rag.app.data
python -m uvicorn rag.app.api:app --port 8000
```

Then open `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/docs`. Run the tests with `python -m pytest -q`.

**Severity service:** run from `machine-learning/` with `pip install -r requirements.txt` and `uvicorn app:app --port 8000`, or use the included Dockerfile. See [`machine-learning/README.md`](machine-learning/README.md#installation-and-execution).

**Data pipeline:** Colab notebooks, run in order `01` → `02` → `04`. See [`data-engineering/README.md`](data-engineering/README.md).

---

## 👥 Team & License


<table align="center">
  <tr>
    <td align="center"><a href="https://github.com/Usf132"><img src="https://github.com/Usf132.png" width="80" height="80" alt="Usf132" /><br /><sub><b>Usf132</b></sub></a></td>
    <td align="center"><a href="https://github.com/MariamAbdelaziz21"><img src="https://github.com/MariamAbdelaziz21.png" width="80" height="80" alt="MariamAbdelaziz21" /><br /><sub><b>MariamAbdelaziz21</b></sub></a></td>
    <td align="center"><a href="https://github.com/ran-da25"><img src="https://github.com/ran-da25.png" width="80" height="80" alt="ran-da25" /><br /><sub><b>ran-da25</b></sub></a></td>
    <td align="center"><a href="https://github.com/Abanob-Ayman"><img src="https://github.com/Abanob-Ayman.png" width="80" height="80" alt="Abanob-Ayman" /><br /><sub><b>Abanob-Ayman</b></sub></a></td>
    <td align="center"><a href="https://github.com/ohanna725"><img src="https://github.com/ohanna725.png" width="80" height="80" alt="ohanna725" /><br /><sub><b>ohanna725</b></sub></a></td>
  </tr>
</table>

Released under the **MIT License**. See [LICENSE](LICENSE).

