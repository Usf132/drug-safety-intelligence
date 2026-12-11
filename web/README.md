# Curelytics Web Application

The `web/` directory contains the Curelytics user interface and its separate API backend. The frontend is a static HTML, CSS, and JavaScript application, while the backend is a Flask API designed to expose the Drug Safety Data Warehouse, RAG service, and ML severity-prediction service.

The repository currently contains two frontend-related layers:

- **Static frontend demo:** `web/frontend/curelytics/` uses local illustrative data and can run independently.
- **Backend integration project:** `web/backend/` contains a Flask notebook implementation that connects to Azure SQL and proxies requests to external RAG and ML services.

> [!IMPORTANT]
> **Data and safety disclaimer:** The static frontend demo uses illustrative/mock data. The backend is designed to query reported adverse-event data from the warehouse and external services. FAERS reports and statistical patterns do not establish causation, incidence, or an individual patient's risk. Model predictions and RAG responses are intended for research and exploratory review only—not diagnosis, treatment, or clinical decision-making.

---

## 📚 Contents

| Area | Documentation | Description |
|:-----|:--------------|:------------|
| **Frontend** | [`frontend/README.md`](frontend/README.md) | Frontend pages, assets, local run instructions, and API client details |
| **Backend** | [`backend/README.md`](backend/README.md) | Flask API, endpoints, Azure SQL access, and external service integrations |
| **Frontend demo** | [`frontend/curelytics/README.md`](frontend/curelytics/README.md) | Static demo setup and local illustrative data behavior |

### What's inside

| # | Component | Responsibility |
|:-:|:----------|:----------------|
| 1 | **Frontend application** | Dashboard, drug explorer, intelligence, analytics, about, and team pages |
| 2 | **Backend API** | REST endpoints for drug search, dashboard analytics, RAG chat, and severity prediction |
| 3 | **Data integration** | Backend access to the Azure SQL data warehouse |
| 4 | **AI/ML integration** | Requests routed to the external RAG and severity-model services |

---

## 🎯 Overview

Curelytics is the web application layer of the Drug Safety Intelligence Platform. It provides a browser-based interface for exploring active ingredients, adverse-event reporting patterns, analytical summaries, and severity-model outputs.

The frontend and backend are maintained as separate components. The frontend demo is intentionally runnable without a backend; the backend notebook represents a separate integration path for connecting the interface to the data warehouse and external intelligence services.

| Area | Description |
|:-----|:------------|
| **Frontend** | HTML5 · CSS3 · Vanilla JavaScript |
| **UI libraries** | Bootstrap 5.3.3 · Bootstrap Icons 1.11.3 |
| **Charts** | Chart.js |
| **Backend** | Python · Flask · Flask-CORS |
| **Database** | Azure SQL Server / SQL Server via `pyodbc` |
| **Database utilities** | SQLAlchemy · parameterized SQL queries |
| **Azure authentication** | Azure Identity · token-based authentication |
| **External services** | RAG API · ML severity prediction API |
| **Frontend serving** | VS Code Live Server or Python static HTTP server |
| **Backend development** | Google Colab notebook; standalone Flask deployment requires extracting the notebook code |

---

## 🧱 Architecture

### Intended integrated flow

```mermaid
flowchart LR
    U["👤 User"] --> FE["🖥️ Curelytics Frontend<br/>HTML · CSS · JavaScript"]
    FE -->|"REST / JSON"| API["⚙️ Flask Backend API"]
    API --> DB[("🗄️ Azure SQL<br/>Data Warehouse")]
    API --> RAG["🔎 External RAG Service"]
    API --> ML["🧠 ML Severity Service"]
    DB --> API
    RAG --> API
    ML --> API
    API --> FE
    FE --> U
```

### Current implementation distinction

| Component | Current repository state |
|:----------|:-------------------------|
| **Static frontend demo** | `web/frontend/curelytics/` has a local `CurelyticsAPI` mock-data layer. Its README states that its methods return illustrative local data without network requests. |
| **Frontend integration version** | `web/frontend/README.md` documents a separate API-connected frontend design using `assets/js/api.js` as a single REST client. Verify the exact deployed copy before assuming both frontend folders behave identically. |
| **Flask backend** | The backend implementation is in `web/backend/backend_code.ipynb`. The tracked `web/backend/main.py` is empty. |
| **RAG service** | The Flask notebook forwards chat requests to an external RAG service; it does not implement the RAG retrieval pipeline itself. |
| **ML service** | The Flask notebook forwards single and batch prediction requests to an external severity model service. |
| **Database** | The backend queries the Azure SQL data warehouse using the `dw` schema. |

The frontend demo can be explored without these integrations. To use live warehouse, RAG, or ML results, the integration frontend must be configured to call a running backend, and the backend must be configured to reach its dependencies.

---

## 🖥️ Frontend

**Location:** `web/frontend/curelytics/`

The application contains six main pages:

| Page | File | Main content |
|:-----|:-----|:-------------|
| **Dashboard** | `index.html` | KPI cards, monthly reporting trend, risk distribution, top ingredients, and recent signal table |
| **Drug Explorer** | `drug-explorer.html` | Active-ingredient search and drug profile |
| **AI Intelligence** | `intelligence.html` | Drug-safety concept guide and severity-prediction interface |
| **Analytics** | `analytics.html` | Reporting trends, risk distribution, ingredient comparison, and adverse-effect categories |
| **About** | `about.html` | Project overview, objectives, architecture, and technology stack |
| **Our Team** | `team.html` | Team member cards |

### Frontend assets

```text
web/
└── frontend/
    ├── README.md
    ├── index.html
    ├── drug-explorer.html
    ├── intelligence.html
    ├── analytics.html
    ├── about.html
    ├── team.html
    │
    └── assets/
        ├── css/
        │   ├── global.css
        │   └── <page>.css
        │
        ├── js/
        │   ├── api.js
        │   ├── main.js
        │   ├── dashboard.js
        │   ├── explorer.js
        │   ├── intelligence.js
        │   └── analytics.js
        │
        └── images/
            ├── curelytics-logo.png
            ├── curelytics-brand-banner.jpg
            └── team/
```

The static demo's `assets/js/api.js` exposes a `CurelyticsAPI` interface backed by local illustrative data. The page scripts use this interface so the data-access implementation can be replaced when connecting a real backend.

For page-level details and the exact demo setup, see [Frontend README](frontend/README.md) and [Static frontend demo README](frontend/curelytics/README.md).

---

## ⚙️ Backend API

**Location:** `web/backend/`

The backend is a Flask application organized in the `backend_code.ipynb` notebook. It exposes endpoints for dashboard analytics, drug data, RAG chat, and ML severity prediction.

### Backend structure

```text
web/backend/
├── README.md
├── backend_code.ipynb
└── main.py
```

The current `main.py` file is empty; the Flask application code is held in the notebook.

### API endpoint groups

| Group | Method | Endpoint | Purpose |
|:------|:------:|:--------|:--------|
| Health | `GET` | `/` | Backend health check |
| Drugs | `GET` | `/api/drugs` | List the first 100 drugs |
| Drugs | `GET` | `/api/drugs/search?name=<term>` | Search drug names |
| Drugs | `GET` | `/api/drug/<drug_name>` | Retrieve a drug profile |
| Dashboard | `GET` | `/api/dashboard` | KPIs, monthly trends, top drugs/reactions, and demographic distributions |
| RAG | `GET` | `/api/rag/health` | Check the external RAG service |
| RAG | `POST` | `/api/chat` | Forward a question to the RAG service |
| ML | `GET` | `/api/ml/health` | Check the external severity-model service |
| ML | `POST` | `/api/predict` | Predict severity for one report |
| ML | `POST` | `/api/predict/batch` | Predict severity for a batch of up to 1,000 reports |

### Example requests

**RAG chat**

```json
{
  "question": "What are common side effects of ibuprofen?"
}
```

**Single severity prediction**

```json
{
  "age_years": 70,
  "weight_kg": 65,
  "sex": "F",
  "reporter_country": "US",
  "occr_country": "US",
  "drug_name": "DUPILUMAB",
  "reactions": ["Sepsis", "Pneumonia"],
  "receive_date": "2026-03-01"
}
```

**Batch severity prediction**

```json
{
  "reports": [
    {
      "age_years": 70,
      "sex": "F",
      "drug_name": "DUPILUMAB",
      "reactions": ["Sepsis"]
    }
  ]
}
```

The backend forwards prediction payloads to the external model service. For the full endpoint behavior, request validation, and configuration, refer to [Backend README](backend/README.md).

---

## 🗄️ Data Warehouse Integration

The Flask backend reads from the Azure SQL `dw` schema:

| Table | Purpose |
|:------|:--------|
| `dw.dim_drug` | Drug dimension and standardized drug attributes |
| `dw.dim_case` | Case/report attributes and seriousness information |
| `dw.dim_patient` | Patient-related report attributes |
| `dw.dim_reaction` | Adverse-reaction terms |
| `dw.dim_date` | Date dimension |
| `dw.fact_drug_safety` | Drug-safety report fact table |

The dashboard endpoint aggregates warehouse information into KPIs, monthly reporting trends, top drugs and reactions, and age, gender, and country distributions.

The reported records originate from spontaneous adverse-event reporting. Counts and co-occurrence patterns should not be interpreted as population incidence or causal effects.

---

## 🔗 External Service Integrations

### RAG service

The Flask backend forwards chat questions to an external Retrieval-Augmented Generation service. The service is configured through the RAG base URL and API key in the notebook environment.

The RAG service has its own implementation and documentation; see the repository's `rag/` directory. The web backend is a proxy/integration layer, not the RAG engine itself.

### ML severity service

The Flask backend forwards single and batch requests to the external severity model service. The model estimates whether a report matches the project's severe-outcome target (death or hospitalization), as defined in the machine-learning model card.

The model output is an exploratory report-prioritization score. It is not a patient-specific clinical risk estimate and does not establish that a drug caused an adverse event. See the [Machine Learning documentation](../machine-learning/README.md).

---

## 🚀 Getting Started

The frontend demo and backend integration have separate setup procedures. Start only the component you need.

### 1. Run the static frontend demo

**Prerequisites:**
- A modern web browser.
- Visual Studio Code with Live Server, or Python for the built-in static server.

**Option A — VS Code Live Server**

1. Open `web/frontend/curelytics/` in Visual Studio Code.
2. Install the Live Server extension if it is not already installed.
3. Right-click `index.html`.
4. Select **Open with Live Server**.

**Option B — Python HTTP server**

```powershell
Set-Location "web/frontend/curelytics"
python -m http.server 5501
```

Open `http://localhost:5501` in your browser.

No backend, database, API key, or frontend build step is required for the static demo. The displayed data is illustrative.

### 2. Run the Flask backend in a notebook

The backend README documents a Google Colab-oriented workflow. The application starts in a background thread:

```python
server_thread = FlaskServerThread(app)
server_thread.start()
```

The API listens on `http://127.0.0.1:5000` in the notebook environment.

Before starting it, configure:
- Python dependencies listed in `web/backend/README.md`.
- Azure authentication and access to the Azure SQL database.
- Database connection helpers expected by the notebook runtime.
- RAG service URL and API key.
- Severity service URL.

The notebook expects `get_db_connection()` and a global `conn` object to be available in its runtime before database-backed endpoints are called.

### 3. Connect an integration frontend

The integration frontend must use the Flask backend's base URL and send requests to the documented API routes. Ensure that:

1. The backend is running and reachable from the browser.
2. The frontend's API base URL points to the correct backend host.
3. CORS permits the frontend origin.
4. The backend can authenticate to Azure SQL.
5. The RAG and ML service URLs are valid and reachable.

The static demo folder uses local data by design. Changing it to live API data requires replacing or adapting its local data layer; starting the Flask backend alone does not automatically connect the demo.

---

## ⚙️ Backend Dependencies

The backend README lists the following Python packages:

```text
flask
flask-cors
sqlalchemy
pyodbc
python-dotenv
requests
azure-identity
azure-core
```

Install them with:

```powershell
pip install flask flask-cors sqlalchemy pyodbc python-dotenv requests azure-identity azure-core
```

The `pyodbc` integration also requires **ODBC Driver 18 for SQL Server** on the machine running the backend.

For exact OS-specific installation guidance and configuration variables, see [Backend README](backend/README.md).

---

## ⚠️ Known Limitations

- **Two frontend modes:** the static demo and the API integration frontend are separate paths. Verify which folder is being deployed before expecting live API data.
- **Notebook-based backend:** the tracked Flask implementation lives in `backend_code.ipynb`; `main.py` is currently empty.
- **Runtime dependencies:** database connection helpers and the global connection object are expected to be configured by the notebook runtime.
- **External services:** RAG and ML prediction depend on independently hosted services. Their availability is not guaranteed by the web repository.
- **CORS configuration:** the notebook currently sets permissive wildcard CORS response headers. Restrict allowed origins and methods before production use.
- **Secrets management:** keep API keys and credentials out of source control. Use environment variables or the platform's secret manager.
- **Demo data:** local frontend demo values are illustrative and must not be presented as real FAERS findings.
- **Incomplete data views:** some frontend modules and endpoints may return empty arrays or omit detailed profile data, depending on the current implementation.
- **No production deployment configuration:** the repository documents local and notebook execution; a production WSGI/hosting setup is not included here.
- **Clinical interpretation:** reporting counts, RAG excerpts, and model scores require careful interpretation and must not be used as a substitute for professional review.

---

## 👥 Team

Curelytics is part of the Drug Safety Intelligence Platform graduation project under the Digital Egypt Pioneers Initiative (DEPI).

For contributor names, roles, and documentation ownership, see the [main project README](../README.md).

---

## 📖 Related Documentation

| Resource | Description |
|:---------|:------------|
| [Main project documentation](../README.md) | Project overview, pipeline, requirements, timeline, and team |
| [Data Engineering](../data-engineering/README.md) | Ingestion, Bronze-to-Silver cleaning, Gold transformations, and SQL warehouse scripts |
| [Machine Learning](../machine-learning/README.md) | Adverse-event report severity model card |
| [RAG](../rag/README.md) | Retrieval, FDA label excerpts, FAERS observations, API, and tests |
| [Frontend](frontend/README.md) | Frontend integration design and API contract |
| [Static frontend demo](frontend/curelytics/README.md) | Run instructions and local mock-data behavior |
| [Backend](backend/README.md) | Flask endpoints, Azure SQL, RAG and ML integrations |

---

<div align="center">

<sub>© 2026 Curelytics · Drug Safety Intelligence · Public adverse-event data is observational and does not establish causation.</sub>

</div>
