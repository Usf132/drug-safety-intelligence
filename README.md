<a id="top"></a>

<div align="center">

<img src="assets/cover.png" alt="Curelytics — Is Your Cure Truly Secure?" width="100%" />

# Curelytics

### Drug Safety Intelligence Platform

**Is Your Cure Truly Secure?**

An end-to-end drug-safety analytics project combining a Bronze → Silver
→ Gold data pipeline, an exploratory adverse-event severity model,
deterministic evidence-grounded question answering, and a browser-based
web application.

<br/>

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white&labelColor=0B1F3A)
![Azure](https://img.shields.io/badge/Microsoft_Azure-0078D4?style=flat-square&logo=microsoftazure&logoColor=white&labelColor=0B1F3A)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white&labelColor=0B1F3A)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white&labelColor=0B1F3A)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white&labelColor=0B1F3A)
![FAISS](https://img.shields.io/badge/FAISS-0467DF?style=flat-square&logo=meta&logoColor=white&labelColor=0B1F3A)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white&labelColor=0B1F3A)
![License](https://img.shields.io/badge/License-MIT-14B8A6?style=flat-square&labelColor=0B1F3A)

**Digital Egypt Pioneers Initiative (DEPI) · Graduation Project**

[About](#about-curelytics) · [Features](#key-features) ·
[Architecture](#system-architecture) · [Components](#project-components)
· [Results](#results--evaluation) · [Setup](#getting-started) ·
[Team](#meet-the-team)

</div>

> [!IMPORTANT]
> **Drug-safety disclaimer:** Curelytics analyzes reported adverse
> events and public drug-label information. FAERS report counts and
> drug–event co-occurrence do not establish causation, incidence, or an
> individual patient's risk. The severity model is an exploratory
> report-level prioritization aid, and RAG output is informational. The
> platform is not intended for diagnosis, treatment, or clinical
> decision-making.

------------------------------------------------------------------------

## Contents

| Section                                                        | What you'll find                               |
|:---------------------------------------------------------------|:-----------------------------------------------|
| [About Curelytics](#about-curelytics)                          | Problem, scope, data sources, and approach     |
| [Key Features](#key-features)                                  | Main platform capabilities                     |
| [System Architecture](#system-architecture)                    | Data flow and service boundaries               |
| [Project Components](#project-components)                      | Data Engineering, ML, RAG, and Web             |
| [Technology Stack](#technology-stack)                          | Technologies by layer                          |
| [Results & Evaluation](#results--evaluation)                   | Dataset overview, model metrics, and RAG tests |
| [Getting Started](#getting-started)                            | Component-specific setup instructions          |
| [Documentation Map](#documentation-map)                        | Detailed documentation by project area         |
| [Limitations & Responsible Use](#limitations--responsible-use) | Known constraints and interpretation guidance  |
| [Meet the Team](#meet-the-team)                                | Contributors and responsibilities              |
| [License](#license)                                            | Project license                                |

------------------------------------------------------------------------

## About Curelytics

**Curelytics** is a Drug Safety Intelligence Platform built around
public, anonymized FDA adverse-event reports, FDA drug-label
information, and standardized drug terminology.

The repository documents coverage for eight active ingredients:

**Acetaminophen · Amoxicillin · Atorvastatin · Ibuprofen · Lisinopril ·
Metformin · Omeprazole · Sertraline**

### The problem

Spontaneous adverse-event data is large, duplicated, and inconsistently
coded. Drug-label content is often unstructured, and reporting patterns
can be over-interpreted when their limitations are not made clear.

### Our approach

Curelytics brings together four connected areas:

| Area                  | Responsibility                                                                                                                                           |
|:----------------------|:---------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Data Engineering**  | Extract source data, validate and clean records, deduplicate reports, and produce Gold dimensional and analytical datasets.                              |
| **Machine Learning**  | Estimate whether a reported case matches the project's severe-outcome label (death or hospitalization), supporting report-level triage.                  |
| **Deterministic RAG** | Retrieve FDA label excerpts and FAERS observations. Application code assembles the response instead of a generative chat model writing the final answer. |
| **Web Application**   | Provide a browser-based interface for drug exploration, dashboard summaries, analytics, RAG questions, and model-output exploration.                     |

### Data sources

| Source                                 | How it is used                                                                       |
|:---------------------------------------|:-------------------------------------------------------------------------------------|
| **FDA openFDA Adverse Events / FAERS** | Public spontaneous adverse-event reports and report-level observations.              |
| **FDA Drug Labels**                    | Adverse-reactions source text retrieved and cited by the RAG service.                |
| **RxNav / RxNorm**                     | Drug concepts, identifiers, names, related concepts, and terminology reference data. |

The ingestion workflow and source-handling details are documented in
[`data-engineering/README.md`](data-engineering/README.md).

------------------------------------------------------------------------

## Key Features

| Capability                      | Description                                                                                                        | Documentation                                                |
|:--------------------------------|:-------------------------------------------------------------------------------------------------------------------|:-------------------------------------------------------------|
| **Medallion data pipeline**     | Raw ingestion, validated Silver Parquet, quality reports, quarantine, deduplication, and Gold star-schema outputs. | [`data-engineering/`](data-engineering/README.md)            |
| **Analytical warehouse assets** | Dimension/fact schema and ETL stored-procedure scripts for Azure SQL.                                              | [`data-engineering/`](data-engineering/README.md#sql-assets) |
| **Severity scoring**            | Single and batch report scoring with risk tiers and model metadata.                                                | [`machine-learning/`](machine-learning/README.md)            |
| **FDA label evidence**          | Verbatim adverse-reactions excerpts with source section, `set_id`, and label date.                                 | [`rag/`](rag/README.md)                                      |
| **FAERS observations**          | Report counts and shares for supported drug and reaction contexts, interpreted as co-occurrence.                   | [`rag/`](rag/README.md)                                      |
| **Evidence-grounded Q&A**       | `POST /ask` with drug routing, out-of-scope refusals, FAISS retrieval, and deterministic answer assembly.          | [`rag/`](rag/README.md)                                      |
| **Web interface**               | Dashboard, Drug Explorer, AI Intelligence, Analytics, About, and Team pages.                                       | [`web/`](web/README.md)                                      |

------------------------------------------------------------------------

## System Architecture

Curelytics contains independently documented data, model, retrieval, and
web layers.

The integrated flow below shows how the services are intended to work
together. The Web backend is a **Flask integration layer**; the RAG and
ML inference APIs are separate **FastAPI services**.

``` mermaid
flowchart TD
    SRC["FDA openFDA events + labels<br/>RxNav / RxNorm"] --> ING["Data ingestion<br/>Google Colab notebooks"]
    ING --> BR[("Bronze<br/>raw source files")]
    BR --> SIL[("Silver<br/>validated Parquet")]
    SIL --> GOLD[("Gold<br/>dimensions, facts, analytics")]
    GOLD --> SQL[("Azure SQL<br/>dw schema")]
    GOLD --> ML["Severity Model API<br/>FastAPI"]
    GOLD --> RAGDATA["RAG source data<br/>labels + FAERS extracts"]
    RAGDATA --> IDX["Embeddings + FAISS index"]
    IDX --> RAG["RAG API<br/>FastAPI"]
    AOAI["Azure OpenAI<br/>query embeddings"] -. "embedding requests" .-> RAG
    USER["Browser / User"] --> WEB["Curelytics Frontend<br/>HTML · CSS · JavaScript"]
    WEB --> WAPI["Web Backend API<br/>Flask"]
    WAPI --> SQL
    WAPI --> RAG
    WAPI --> ML
    SQL --> WAPI
    RAG --> WAPI
    ML --> WAPI
    WAPI --> WEB
```

### Component boundaries

| Component              | Responsible for                                                                                                                   | Not responsible for                                                        |
|:-----------------------|:----------------------------------------------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------|
| **Data Engineering**   | Source extraction, quality controls, Bronze/Silver/Gold transformations, and warehouse SQL assets.                                | Serving browser HTTP requests or training the ML model inside the Web API. |
| **Azure SQL**          | Storing the dimensional warehouse queried by the Web backend.                                                                     | Hosting RAG retrieval or ML inference logic.                               |
| **Severity Model API** | Loading a trained scikit-learn pipeline and serving single/batch predictions through FastAPI.                                     | Clinical risk assessment or causal inference.                              |
| **RAG API**            | Loading label/FAERS data and a FAISS index, routing supported questions, retrieving evidence, and building deterministic answers. | Generating free-form final answers with a chat LLM.                        |
| **Web Frontend**       | Rendering pages and charts and sending browser requests through a shared API client.                                              | Direct access to Azure SQL or storage of server-side credentials.          |
| **Web Backend**        | Flask routes, Azure SQL queries, and proxying requests to the external RAG and ML APIs.                                           | Hosting the RAG retrieval implementation or training/loading the model.    |

> [!NOTE]
> The Web API is not the same application as either independent FastAPI
> service. `web/backend/` contains a Flask notebook integration layer.
> `rag/` and `machine-learning/` contain their own FastAPI applications.

------------------------------------------------------------------------

## Project Components

### 1. Data Engineering

**Directory:** [`data-engineering/`](data-engineering/README.md)

The pipeline combines RxNav/RxNorm, openFDA Adverse Events, and FDA Drug
Labels for the eight supported ingredients.

| Stage               | Main activities                                                                                                         | Outputs                                             |
|:--------------------|:------------------------------------------------------------------------------------------------------------------------|:----------------------------------------------------|
| **Ingestion**       | Pull external source records and stage raw files.                                                                       | JSONL/source files and manifest                     |
| **Bronze → Silver** | Validate and normalize source records, preserve traceability, produce quality reports, and quarantine rejected records. | Validated Parquet datasets                          |
| **Silver → Gold**   | Deduplicate reports and build patient, case, drug, reaction, and fact outputs.                                          | Gold CSV dimensions, facts, and drug–reaction pairs |
| **SQL assets**      | Define relational/warehouse objects and ETL procedures.                                                                 | SQL scripts for the documented database contexts    |

**Execution model:** The notebooks are designed for Google Colab and
interact with Google Drive and Azure Data Lake Storage (ADLS). They are
not a single local CLI pipeline. Follow the recommended notebook order
and review all write controls and target paths before writing to cloud
storage.

``` text
data-engineering/
├── README.md
├── notebooks/
│   ├── 01_data_ingestion.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_data_transformation.py
│   └── 04_etl_pipeline.ipynb
└── sql/
    ├── database_schema.sql
    ├── stored_procedures.sql
    └── warehouse_schema.sql
```

> [!WARNING]
> The SQL scripts do not all use the same dialect: the initial
> relational schema is MySQL-style, while the warehouse schema and
> stored procedures target Azure SQL. Review dependencies and execution
> order before running them.

### 2. Machine Learning — Severity Model

**Directory:** [`machine-learning/`](machine-learning/README.md)

The model is a tuned `HistGradientBoostingClassifier` wrapped in a
scikit-learn `Pipeline`. It classifies FAERS reports against the
project's severe reported-outcome definition: death or hospitalization
(`DE` / `HO`).

Its intended use is **ranking reports for further analyst review**, not
predicting an individual patient's clinical outcome.

| Item           | Documented implementation                                          |
|:---------------|:-------------------------------------------------------------------|
| Model          | `HistGradientBoostingClassifier` in a scikit-learn Pipeline        |
| Target         | Death or hospitalization reported for the case                     |
| Training data  | Gold-layer warehouse tables                                        |
| Data split     | Chronological: 64% train, 16% validation, 20% test                 |
| Serving        | FastAPI (`machine-learning/app.py`)                                |
| Main endpoints | `POST /predict`, `POST /predict/batch`, `GET /model-info`          |
| Artifacts      | `model/severity_model.joblib` and `model/severity_model_info.json` |

The output score is not a calibrated clinical probability and is not a
prediction about an individual patient. See the model card for input
fields, preprocessing, thresholds, metrics, and limitations.

### 3. Deterministic RAG

**Directory:** [`rag/`](rag/README.md)

The RAG service answers supported questions using two evidence sources:

1.  **FDA drug-label adverse-reactions sections**, quoted with source
    metadata.
2.  **FAERS report counts and shares** for supported drug/reaction
    contexts.

**Answer-generation boundary:** Azure OpenAI is used to create query
embeddings for selected retrieval paths. FAISS performs similarity
search, while Python routing, matching, FAERS lookup, deduplication, and
answer-building code assemble the final response. A generative chat
model does **not** write the user-facing answer in the current service.

| Item                 | Documented implementation                                                   |
|:---------------------|:----------------------------------------------------------------------------|
| API framework        | FastAPI                                                                     |
| Retrieval            | FAISS `IndexFlatIP` over normalized embeddings                              |
| Embedding deployment | Azure OpenAI `text-embedding-3-small`                                       |
| Main endpoints       | `GET /health`, `POST /ask`                                                  |
| Coverage             | Eight supported ingredients; FDA label adverse-reactions sections           |
| Answer content       | Label excerpts, FAERS observations, and a fixed UC5/UC6 unavailable message |

Questions outside the supported coverage or scope are refused or
identified as unanswered. Every answer ends with **“This is not medical
advice.”**

### 4. Web Application

**Directory:** [`web/`](web/README.md)

The Web layer currently contains a static multi-page frontend and a
Flask backend integration layer.

#### Frontend pages

| Page            | File                              | Purpose                                                                             |
|:----------------|:----------------------------------|:------------------------------------------------------------------------------------|
| Dashboard       | `web/frontend/index.html`         | KPI cards, monthly trend, risk distribution, top ingredients, and signal-table area |
| Drug Explorer   | `web/frontend/drug-explorer.html` | Active-ingredient search and basic profile display                                  |
| AI Intelligence | `web/frontend/intelligence.html`  | RAG chat and severity-model prediction interface                                    |
| Analytics       | `web/frontend/analytics.html`     | Summary values and Chart.js visualizations                                          |
| About           | `web/frontend/about.html`         | Project overview, objectives, architecture, and technologies                        |
| Our Team        | `web/frontend/team.html`          | Team cards and contributor placeholders                                             |

**Frontend stack:** HTML5, CSS3, Vanilla JavaScript, Bootstrap 5.3.3,
Bootstrap Icons, Chart.js, and Fetch API. The current frontend does not
require React or an npm build.

**Web backend:** Flask API that queries Azure SQL and forwards RAG/ML
requests to the separate services. The implementation is currently in
`web/backend/backend_code.ipynb`; `web/backend/main.py` is empty. The
notebook expects its database connection objects/helpers to be supplied
by the runtime.

See [`web/README.md`](web/README.md),
[`web/frontend/README.md`](web/frontend/README.md), and
[`web/backend/README.md`](web/backend/README.md) for implementation
details and run instructions.

------------------------------------------------------------------------

## Technology Stack

| Layer                      | Technologies                                                                                      |
|:---------------------------|:--------------------------------------------------------------------------------------------------|
| **Data Engineering**       | Python, pandas, NumPy, PyArrow, Google Colab, openFDA, RxNav/RxNorm, T-SQL / Azure SQL, ADLS Gen2 |
| **Machine Learning**       | scikit-learn `HistGradientBoostingClassifier`, joblib, FastAPI                                    |
| **RAG & Retrieval**        | Azure OpenAI embeddings, FAISS, FastAPI, Python                                                   |
| **Web Frontend**           | HTML5, CSS3, Vanilla JavaScript, Bootstrap, Bootstrap Icons, Chart.js                             |
| **Web API**                | Flask, Flask-CORS, Requests, pyodbc, SQLAlchemy (dependency listed)                               |
| **Cloud & Infrastructure** | Azure Data Lake Storage Gen2, Azure SQL, Azure OpenAI, Azure Identity, Docker (severity service)  |

------------------------------------------------------------------------

## Results & Evaluation

> [!NOTE]
> The values below are reproduced from repository documentation and
> committed model metadata references. They are not presented as fresh
> pipeline executions or test runs performed while editing this README.

### Dataset overview

| Item                            |  Documented value | Source                                                  |
|:--------------------------------|------------------:|:--------------------------------------------------------|
| Ingredients in project coverage |             **8** | Data Engineering / RAG documentation                    |
| Gold `dim_case` / `dim_patient` | 333,475 rows each | Saved ML notebook output, as recorded in project README |
| Gold `dim_drug`                 |        5,632 rows | Saved ML notebook output, as recorded in project README |
| Gold `fact_drug_safety`         |    1,584,669 rows | Saved ML notebook output, as recorded in project README |
| ML modeling population          |   329,700 reports | Saved ML notebook output, as recorded in project README |

The ML modeling population is not identical to the warehouse
case-dimension row count. See
[`machine-learning/README.md`](machine-learning/README.md) for dataset
construction details.

### Severity model — test metrics

The repository's model metadata reports the following test metrics at
the shipped threshold of `0.4`:

|  ROC-AUC  |  PR-AUC   |  Recall   | Precision |    F1     | Accuracy |
|:---------:|:---------:|:---------:|:---------:|:---------:|:--------:|
| **0.830** | **0.709** | **0.852** | **0.522** | **0.647** | **0.70** |

The severe-report base rate is documented at approximately 33%. Because
class weighting is used, the model score must not be interpreted as a
calibrated probability. Threshold and metric values are dataset- and
time-period-specific, not guarantees of future performance.

### RAG implementation and testing

| Item               | Documented status                                                                                                            |
|:-------------------|:-----------------------------------------------------------------------------------------------------------------------------|
| Label/FAISS corpus | 8,696 chunks; 951 label sections, 570 usable (as reported in `rag/README.md`)                                                |
| Retrieval          | Exact FAISS `IndexFlatIP` search over normalized vectors                                                                     |
| Final answer       | Deterministic Python assembly; no current generative chat-model answer step                                                  |
| UC5/UC6            | Analytical output is not currently available; answer includes a fixed unavailable message                                    |
| Test results       | RAG README records 55 passed / 30 skipped offline, and 85 passed with Azure-gated tests enabled at the documented check date |

These are recorded test outputs, not a fresh test run for this README
update. See [`rag/README.md`](rag/README.md) for its verification date
and test prerequisites.

------------------------------------------------------------------------

## Getting Started

Each component has its own dependencies and runtime. **There is no
single command that starts the entire platform.**

### 1. Clone the repository

``` bash
git clone https://github.com/Usf132/drug-safety-intelligence.git
cd drug-safety-intelligence
```

### 2. Data Engineering pipeline

Open the notebooks in Google Colab and follow the execution sequence
documented in
[`data-engineering/README.md`](data-engineering/README.md):

1.  `01_data_ingestion.ipynb`
2.  `02_data_cleaning.ipynb`
3.  `03_data_transformation.py` — transformation functions used by the
    Gold workflow
4.  `04_etl_pipeline.ipynb`

Configure Google Drive, source/API access, Azure authentication, ADLS
paths, and all write controls before executing cloud writes. Start with
dry-run settings where supported.

### 3. Run the RAG API

The documented local setup uses Python 3.11 and an Azure CLI login for
the required Azure resources.

From the repository root, create and activate a virtual environment,
then run:

``` powershell
pip install -r requirements-dev.txt
az login
python -m rag.app.storage
python -m rag.app.data
python -m uvicorn rag.app.api:app --port 8000
```

- Health check: `http://127.0.0.1:8000/health`
- API documentation: `http://127.0.0.1:8000/docs`

The RAG service needs access to its ADLS source files and Azure OpenAI
embedding resource. Follow [`rag/README.md`](rag/README.md) for required
roles, settings, cache behavior, smoke tests, and test execution.

### 4. Run the severity model API

The ML service is documented separately under
[`machine-learning/`](machine-learning/README.md). Install its
dependencies and start its FastAPI app from the correct working
directory according to that README.

The documented endpoint paths include:

- `POST /predict`
- `POST /predict/batch`
- `GET /model-info`

> [!NOTE]
> The exact ML runtime and model artifact setup are documented in the ML
> README. Do not assume the RAG requirements file is interchangeable
> with the ML requirements file.

### 5. Run the Web frontend

From the repository root:

``` bash
cd web/frontend
python -m http.server 5501
```

Open `http://localhost:5501`.

The frontend uses CDN-hosted Bootstrap, Bootstrap Icons, and Chart.js,
so the browser needs access to those CDNs.

### 6. Run the Web backend integration

The Web API is implemented in `web/backend/backend_code.ipynb`, not in
`main.py`.

Open the notebook in Google Colab or a compatible Jupyter runtime,
install dependencies listed in
[`web/backend/README.md`](web/backend/README.md), configure the Azure
SQL connection helpers and RAG key, execute the notebook cells, and
start its Flask server thread.

To connect the frontend to the Flask service:

1.  Set `API_BASE_URL` in `web/frontend/assets/js/api.js` to a backend
    URL reachable from the browser.
2.  Configure Flask CORS for the frontend origin.
3.  Keep database credentials and API keys on the server side.

> [!IMPORTANT]
> The frontend, Flask proxy, RAG service, and ML service are separate
> operations. Starting the static frontend does not start the backend or
> inference services automatically.

------------------------------------------------------------------------

## Documentation Map

Each project area has its own README with implementation-specific
details.

| Project area      | Documentation                                              | Scope                                                                          |
|:------------------|:-----------------------------------------------------------|:-------------------------------------------------------------------------------|
| Overall project   | [`README.md`](README.md)                                   | Main entry point, architecture, results, and run paths                         |
| Data Engineering  | [`data-engineering/README.md`](data-engineering/README.md) | Ingestion, cleaning, transformations, Gold outputs, and SQL assets             |
| Machine Learning  | [`machine-learning/README.md`](machine-learning/README.md) | Model card, features, evaluation, inference API, and responsible use           |
| RAG               | [`rag/README.md`](rag/README.md)                           | Retrieval workflow, evidence sources, API, cache, tests, and limitations       |
| Web overview      | [`web/README.md`](web/README.md)                           | Frontend/backend architecture and integration                                  |
| Web frontend      | [`web/frontend/README.md`](web/frontend/README.md)         | Pages, static assets, API client, configuration, and browser behavior          |
| Web backend       | [`web/backend/README.md`](web/backend/README.md)           | Flask routes, database access, proxy services, notebook setup, and limitations |
| Project documents | [`docs/README.md`](docs/README.md)                         | Planning and project documentation artifacts                                   |

------------------------------------------------------------------------

## Limitations & Responsible Use

Curelytics is an educational and research-oriented software project. Its
outputs require context and qualified review and must not be used as the
sole basis for medical or pharmacovigilance decisions.

### Data and analytical limitations

- FAERS is a voluntary spontaneous-reporting system. Reports may be
  under-reported, duplicated, incomplete, or affected by reporting
  biases.
- Report counts and drug–event co-occurrence describe submitted reports;
  they are not incidence rates, causal effects, or patient-level risk
  estimates.
- Current project coverage is limited to the eight documented
  ingredients.
- RAG label coverage focuses on adverse-reactions sections. Dosing,
  interactions, contraindications, boxed warnings, and pregnancy-related
  questions are outside supported coverage or are refused/not answered.
- UC5/UC6 analytical findings are not currently implemented in the RAG
  answer.

### Machine-learning limitations

- The model predicts a report-level label derived from death or
  hospitalization fields, not an individual's future clinical outcome.
- Its score is not calibrated as a clinical probability; class weighting
  influences score interpretation.
- The feature set, target definition, and reporting patterns depend on
  the available historical dataset and can drift over time.
- Model output is for exploratory report prioritization and requires
  human review.

### Web integration limitations

- The Flask backend is currently notebook-based. `web/backend/main.py`
  is empty and is not a ready-to-run app entry point.
- The notebook expects runtime-provided SQL connection objects/helpers.
- The frontend currently contains an environment-specific ngrok base URL
  that may expire or change.
- The frontend calls `GET /` through a `health()` wrapper, but the
  current Flask notebook does not implement that route.
- The frontend `signals()` method returns an empty array; Dashboard
  signal rows and the risk chart derived from signal rows are therefore
  not populated through that path.
- The drug-profile endpoint currently returns an empty `effects` array.
- The Analytics UI exposes period/ingredient filters, but the current
  API client does not apply those values as server-side filters to
  `/api/dashboard`.
- The ML prediction helper in the frontend uses a fixed illustrative
  example profile rather than patient-entered data.
- The navigation status label is not a live health check of the Flask
  backend.
- The Web Team page's image files are empty placeholders. Names, roles,
  biographies, and LinkedIn links on that page still require approved
  final content.
- The Flask notebook's wildcard CORS behavior is permissive development
  configuration and must be restricted before production use.
- A complete production deployment configuration for the Flask Web API
  is not currently included.

### Security and privacy

- Keep API keys, Azure credentials, and SQL connection strings on the
  server side; never place them in browser JavaScript.
- Use HTTPS for deployed web and API services.
- Restrict CORS to approved frontend origins and required
  methods/headers.
- Add appropriate authentication, authorization, and rate limiting
  before exposing APIs publicly.
- Do not submit personally identifiable or confidential patient
  information to the demo application.

> [!WARNING]
> Curelytics is not a clinical decision-support system. Its outputs are
> informational and exploratory; they require context and qualified
> human review.

------------------------------------------------------------------------

## Meet the Team

<div align="center">

### THE TEAM BEHIND CURELYTICS

*Five contributors. One mission. Smarter drug safety intelligence.*

</div>

<table align="center">
<tr>
<td align="center" width="180">
<a href="https://github.com/Usf132">
<img src="https://github.com/Usf132.png" width="100" alt="Youssef Saad"/>
</a>

**Youssef Saad**

<img src="https://img.shields.io/badge/TEAM_LEAD-36C5D9?style=flat-square&labelColor=101B2D" alt="Team Lead"/>

**AI Engineer**

<sub>Data Engineering</sub>

<a href="https://www.linkedin.com/in/youssef-saad-dev/">LinkedIn ↗</a>

</td>
<td align="center" width="180">
<a href="https://github.com/MariamAbdelaziz21">
<img src="https://github.com/MariamAbdelaziz21.png" width="100" alt="Mariam Abdelaziz"/>
</a>

**Mariam Abdelaziz**

<img src="https://img.shields.io/badge/ML_ENGINEER-8250DF?style=flat-square" alt="ML Engineer"/>

**ML Engineer**

<sub>Data Engineering</sub>

<a href="https://www.linkedin.com/in/mariam-abdelaziz221/">LinkedIn
↗</a>

</td>
<td align="center" width="180">
<a href="https://github.com/ohanna725">
<img src="https://github.com/ohanna725.png" width="100" alt="Olivia Hanna"/>
</a>

**Olivia Hanna**

<img src="https://img.shields.io/badge/ETL_&_WAREHOUSE-D97706?style=flat-square" alt="ETL and Warehouse"/>

**ETL & Warehouse**

<sub>Data Engineering</sub>

<a href="https://www.linkedin.com/in/olivia-hanna-a8b866367/">LinkedIn
↗</a>

</td>
<td align="center" width="180">
<a href="https://github.com/ran-da25">
<img src="https://github.com/ran-da25.png" width="100" alt="Randa Gomaa"/>
</a>

**Randa Gomaa**

<img src="https://img.shields.io/badge/BACKEND-16A34A?style=flat-square" alt="Backend"/>

**Backend Developer**

<sub>Data Engineering</sub>

<a href="https://www.linkedin.com/in/randa-mosallem-656738342/">LinkedIn
↗</a>

</td>
<td align="center" width="180">
<a href="https://github.com/Abanob-Ayman">
<img src="https://github.com/Abanob-Ayman.png" width="100" alt="Abanob Ayman"/>
</a>

**Abanob Ayman**

<img src="https://img.shields.io/badge/FRONTEND-DB2777?style=flat-square" alt="Frontend"/>

**Frontend Developer**

<sub>Data Engineering</sub>

<a href="https://www.linkedin.com/in/abanob-ayman-a108a1344/">LinkedIn
↗</a>

</td>
</tr>
</table>

<div align="center">

<img src="https://img.shields.io/badge/BUILT_WITH-COLLABORATION-101B2D?style=flat-square" alt="Built with collaboration"/>
<img src="https://img.shields.io/badge/POWERED_BY-INNOVATION-36C5D9?style=flat-square" alt="Powered by innovation"/>

</div>

### Team contributions

| Member                                                   | Documented contributions                                                                                                |
|:---------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------|
| [Youssef Saad](https://github.com/Usf132)                | Project architecture, Azure infrastructure, RAG implementation, warehouse development, data cleaning, and documentation |
| [Mariam Abdelaziz](https://github.com/MariamAbdelaziz21) | Data ingestion, severity classification model, FastAPI service, and Docker configuration                                |
| [Olivia Hanna](https://github.com/ohanna725)             | Database design, warehouse schema, stored procedures, and ETL pipeline                                                  |
| [Randa Gomaa](https://github.com/ran-da25)               | Warehouse architecture and backend integration of RAG and ML services                                                   |
| [Abanob Ayman](https://github.com/Abanob-Ayman)          | Requirements documentation, dashboard, and website frontend                                                             |

------------------------------------------------------------------------

## License

Released under the **MIT License**. See [`LICENSE`](LICENSE).

<p align="right"><a href="#top">↑ Back to top</a></p>
