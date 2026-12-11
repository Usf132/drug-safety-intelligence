# Curelytics Backend API

The `web/backend/` directory contains the Flask API integration layer for the **Curelytics — Drug Safety Intelligence Platform**. It exposes REST endpoints for drug lookup, dashboard analytics, external RAG chat, and ML severity prediction, while querying the Azure SQL Drug Safety Data Warehouse.

> [!IMPORTANT]
> **Implementation status:** The Flask application is currently maintained in `backend_code.ipynb`. The tracked `main.py` file is empty. The notebook is designed for a Google Colab-oriented runtime and depends on database connection objects/helpers supplied by that environment. This README documents the implementation that exists in the repository; it does not imply that a standalone production service is already packaged.

> [!WARNING]
> **Safety and interpretation:** Adverse-event reports are observational. Report counts and co-occurrence patterns do not establish causality, incidence, or an individual patient's risk. The external severity model and RAG service provide exploratory information only. This API is not intended for diagnosis, treatment, or clinical decision-making.

---

## 📚 Contents

| Area | Description |
|:-----|:------------|
| [Overview](#-overview) | Backend responsibilities and technology stack |
| [Architecture](#-architecture) | API, Azure SQL, RAG, and ML service relationships |
| [Project Structure](#-project-structure) | Current backend files and notebook sections |
| [API Reference](#-api-reference) | Routes, methods, inputs, and behavior |
| [Data Warehouse](#-data-warehouse-integration) | SQL schema and dashboard aggregations |
| [External Services](#-external-service-integrations) | RAG and severity-model proxies |
| [Getting Started](#-getting-started) | Notebook setup and standalone extraction notes |
| [Configuration](#-configuration) | Runtime settings and secrets |
| [Dependencies](#-dependencies) | Python packages and ODBC driver |
| [Limitations](#-known-limitations) | Current implementation constraints |

---

## 🎯 Overview

The backend acts as a **REST API and integration layer** between a browser-based Curelytics frontend, the Azure SQL data warehouse, and two independently hosted intelligence services.

### Responsibilities

- **Drug data access:** list drugs, search by name, and retrieve a basic drug profile.
- **Dashboard analytics:** aggregate report KPIs, seriousness breakdown, monthly trends, top drugs/reactions, and demographic distributions.
- **RAG proxy:** forward a question to the external Retrieval-Augmented Generation service and return its response.
- **ML proxy:** forward single-report or batch severity-prediction requests to the external model service.
- **Database access:** execute SQL Server queries against the warehouse's `dw` schema.
- **Health checks:** expose endpoints for checking the RAG and ML services.

### Technology Stack

| Layer | Technology |
|:------|:-----------|
| Language | Python |
| API framework | Flask |
| CORS | Flask-CORS |
| Database | Azure SQL / Microsoft SQL Server |
| Database driver | `pyodbc` |
| Query utilities | SQLAlchemy is listed as a dependency; notebook query helper uses a DB-API cursor |
| HTTP integration | Requests |
| Azure authentication packages | Azure Identity · Azure Core |
| Runtime documented by the project | Google Colab notebook |
| External intelligence | RAG API · ML severity API |

---

## 🧱 Architecture

### Request flow

```mermaid
flowchart LR
    Client["Curelytics Frontend / API Client"] -->|"HTTP · JSON"| Flask["Flask Backend API"]
    Flask -->|"SQL queries"| SQL[("Azure SQL Data Warehouse")]
    Flask -->|"POST /ask · API key"| RAG["External RAG Service"]
    Flask -->|"POST /predict"| ML["External ML Severity Service"]
    SQL --> Flask
    RAG --> Flask
    ML --> Flask
    Flask -->|"JSON response"| Client
```

### Responsibility boundaries

| Component | Responsibility |
|:----------|:----------------|
| **Flask backend** | Defines HTTP routes, validates selected request fields, queries SQL, and forwards requests to external services |
| **Azure SQL warehouse** | Stores the dimensional drug-safety model queried by the API |
| **RAG service** | Performs the separately hosted retrieval/question-answering workflow; the Flask backend only forwards requests |
| **ML severity service** | Performs the separately hosted severity prediction; the Flask backend only forwards prediction payloads |
| **Frontend** | Calls the API and presents returned information; the static demo is a separate local-data implementation |

The backend does not contain the RAG retrieval pipeline or the ML model implementation. Those are external services with their own deployment and documentation.

---

## 📁 Project Structure

```text
web/
└── backend/
    ├── README.md
    ├── backend_code.ipynb   # Flask application and endpoint implementation
    └── main.py              # Currently empty
```

### Notebook sections

The current `backend_code.ipynb` is organized into these implementation areas:

| # | Section | Responsibility |
|:-:|:--------|:----------------|
| 1 | Imports & App Setup | Create the Flask app and configure Flask-CORS |
| 2 | RAG Integration | RAG health check and chat proxy |
| 3 | Database Helpers | Serialize SQL values and execute parameterized queries |
| 4 | Drug Endpoints | List, search, and retrieve drug profiles |
| 5 | Dashboard Analytics | Aggregate warehouse KPIs and distributions |
| 6 | CORS Response Headers | Add permissive CORS response headers |
| 7 | ML Severity Integration | ML health check and single/batch prediction proxies |
| 8 | Background Server | Run Flask through a notebook-friendly background thread |

---

## 🔌 API Reference

All routes below are defined in the Flask notebook. Unless otherwise stated, successful responses are JSON.

### Root and service health

| Method | Endpoint | Description |
|:------:|:---------|:------------|
| `GET` | `/` | Not implemented in the current notebook |
| `GET` | `/api/rag/health` | Checks the external RAG service |
| `GET` | `/api/ml/health` | Checks the external ML severity service |

The current notebook does **not** define a root `/` route. Do not treat it as an implemented health endpoint.

### Drug endpoints

| Method | Endpoint | Description | Main behavior |
|:------:|:---------|:------------|:--------------|
| `GET` | `/api/drugs` | List drugs | Returns up to 100 rows from `dw.dim_drug` |
| `GET` | `/api/drugs/search?name=<term>` | Search drugs | Searches `name` and `name_norm`; returns up to 50 matches |
| `GET` | `/api/drug/<drug_name>` | Drug profile | Looks up one matching drug and returns a basic profile |

#### List drugs

```http
GET /api/drugs
```

The response contains `success`, `count`, and `data`. The query selects drug identifiers, names, normalized names, drug class, route, dose form, and status from `dw.dim_drug`.

#### Search drugs

```http
GET /api/drugs/search?name=ibuprofen
```

The `name` query parameter is required. An empty value returns HTTP `400`. The search uses SQL `LIKE` against `name` and `name_norm`, with a maximum of 50 returned rows.

#### Retrieve a drug profile

```http
GET /api/drug/IBUPROFEN
```

The route looks up one drug by exact name and returns fields mapped into a basic profile:

- `name`
- `category` (drug class, or `Unknown`)
- `description` (generated as a simple label)
- `effects` (currently an empty array)

A missing drug returns HTTP `404`. The current implementation queries `dim_drug` without the `dw.` schema prefix, unlike the other warehouse queries; ensure the runtime's default schema supports this or qualify the table before deployment.

### Dashboard analytics

| Method | Endpoint | Description |
|:------:|:---------|:------------|
| `GET` | `/api/dashboard` | Returns aggregated warehouse metrics and distributions |

The response contains these top-level fields:

| Response field | What it contains |
|:---------------|:-----------------|
| `status` | `success` when the query bundle completes |
| `kpis` | Distinct report, drug, and reaction counts; serious and non-serious report counts |
| `serious_breakdown` | Serious, non-serious, and unknown case counts |
| `monthly_trend` | Report counts grouped by FDA date (year and month) |
| `top_drugs` | Top 10 drugs by distinct report count |
| `top_reactions` | Top 10 reactions by distinct report count |
| `age_distribution` | Reports grouped into age bands |
| `gender_distribution` | Reports grouped by sex |
| `country_distribution` | Top 10 occurrence countries by report count |

The age bands are: `Under 18`, `18-29`, `30-44`, `45-59`, `60-74`, `75+`, and `Unknown`.

### RAG chat

| Method | Endpoint | Description |
|:------:|:---------|:------------|
| `POST` | `/api/chat` | Forwards a question to the external RAG service |

**Request body**

```json
{
  "question": "What are common side effects of ibuprofen?"
}
```

**Validation and behavior**

- `question` is required and must not be empty.
- Questions longer than 1,000 characters are rejected with HTTP `400`.
- The backend sends the question to the RAG service's `/ask` endpoint.
- The `RAG_API_KEY` is sent using the `X-API-Key` request header.
- The external service response body and HTTP status are forwarded when JSON can be parsed.
- A missing server API key returns HTTP `500`.

**RAG health check**

```http
GET /api/rag/health
```

The backend calls the external service's `/health` endpoint. A timeout is returned as HTTP `504`; connection or invalid-JSON errors are returned as HTTP `502`.

### ML severity prediction

| Method | Endpoint | Description |
|:------:|:---------|:------------|
| `GET` | `/api/ml/health` | Checks the external severity service |
| `POST` | `/api/predict` | Forwards one report for severity prediction |
| `POST` | `/api/predict/batch` | Forwards a batch of reports; maximum 1,000 |

#### Single prediction request

```http
POST /api/predict
Content-Type: application/json
```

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

The backend requires a non-empty JSON object and forwards it to the external service's `/predict` endpoint. The model's input schema and output semantics are owned by that service.

#### Batch prediction request

```http
POST /api/predict/batch
Content-Type: application/json
```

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

The `reports` field must be a non-empty list of JSON objects. More than 1,000 items, an empty list, or non-object entries return HTTP `400`.

**Timeout and service errors**

| Condition | Endpoint behavior |
|:-----------|:------------------|
| ML health service cannot be reached | HTTP `503` |
| Single prediction request times out | HTTP `504` |
| Batch prediction request times out | HTTP `504` |
| Prediction service cannot be reached | HTTP `503` |

---

## 🗄️ Data Warehouse Integration

The database-backed endpoints query the Azure SQL warehouse's `dw` schema.

| Table | Role in the API |
|:------|:----------------|
| `dw.dim_drug` | Drug names, identifiers, class, route, dose form, and status |
| `dw.dim_case` | Case/report attributes, including seriousness and patient key |
| `dw.dim_patient` | Patient/report attributes such as age, sex, and occurrence country |
| `dw.dim_reaction` | Reaction terms |
| `dw.dim_date` | Calendar attributes used for monthly trend aggregation |
| `dw.fact_drug_safety` | Fact table used to count distinct cases and aggregate drug/reaction reports |

### Dashboard calculations

The dashboard endpoint calculates:

1. Distinct case/report count.
2. Distinct drugs and reactions represented in the fact table.
3. Serious and non-serious distinct case counts using `dim_case.serious`.
4. Monthly distinct report counts using `dim_date.full_date` via `date_fda_key`.
5. Top 10 drugs and top 10 reactions by distinct report count.
6. Age, sex, and occurrence-country distributions.

The queries use `COUNT(DISTINCT ...)` for report counts. These values describe records in the reporting warehouse and should not be interpreted as population rates or causal evidence.

### Database helper behavior

The notebook defines:

- `serialize_value(value)`: converts `datetime`/`date` values to ISO-formatted strings and `Decimal` values to floats.
- `execute_query(sql, params=())`: executes a SQL statement through the global `conn` cursor and returns rows as dictionaries.

The search endpoint uses parameter placeholders for user-supplied search values. The notebook expects the connection to be created and made available in the runtime separately.

---

## 🔗 External Service Integrations

### RAG service

The Flask app forwards questions to the external RAG service:

| Setting | Current notebook value / behavior |
|:--------|:----------------------------------|
| Base URL | `https://app-curelytics-rag-2026.azurewebsites.net` |
| Health path | `/health` |
| Question path | `/ask` |
| Authentication header | `X-API-Key` |
| API key source | Google Colab `userdata.get("RAG_API_KEY")` |

The retrieval workflow is not implemented in this Flask backend. See the repository's `rag/` documentation for the RAG service itself.

### ML severity service

The Flask app forwards health and prediction requests to the external severity service.

| Setting | Current notebook value / behavior |
|:--------|:----------------------------------|
| Base URL | `http://severityapi26258.uaenorth.azurecontainer.io:8000` |
| Health path | `/health` |
| Single prediction path | `/predict` |
| Batch prediction path | `/predict/batch` |

The model implementation is external to this backend repository path. The Flask app does not train or load the model; it sends the request payload and returns the service response.

---

## 🚀 Getting Started

### 1. Runtime prerequisites

The documented notebook workflow uses Google Colab. Before calling the routes, the runtime must provide:

- The Python packages listed in [Dependencies](#-dependencies).
- Network access to the Azure SQL database and external RAG/ML services.
- A configured SQL Server connection.
- A global `conn` object used by `execute_query()`.
- A `get_db_connection()` helper used by the drug-profile route.
- A Colab secret named `RAG_API_KEY` (or an adapted environment-variable configuration).

The repository's current `main.py` is empty; running `python main.py` will not start this Flask application.

### 2. Open and run the notebook

1. Open `web/backend/backend_code.ipynb` in Google Colab or a compatible Jupyter environment.
2. Install the required Python packages in the notebook environment.
3. Configure Azure SQL connectivity and define `conn` and `get_db_connection()` before executing database-backed endpoints.
4. Configure the RAG API key in Colab Secrets as `RAG_API_KEY`.
5. Execute the notebook cells in order so the Flask app, routes, and server thread are defined.
6. Start the server using the final notebook cell:

```python
server_thread = FlaskServerThread(app)
server_thread.start()
```

The notebook's `FlaskServerThread` binds to `0.0.0.0` on port `5000` by default. From the same runtime, the API is typically reachable at `http://127.0.0.1:5000`. External browser access may require a separately configured tunnel or hosting environment; the notebook does not itself configure a public URL.

To stop the background server:

```python
server_thread.stop()
```

### 3. Standalone deployment (not currently packaged)

The README's earlier standalone instructions require extracting the notebook cells into a Python application module. The tracked `main.py` is empty, so there is no ready-to-run standalone entry point in the current repository state.

A standalone deployment would also need explicit database initialization, secret configuration, dependency installation, and a production WSGI server. The notebook's development server thread should not be treated as a production deployment setup.

---

## ⚙️ Configuration

The notebook currently defines service URLs directly in code and reads the RAG key from Colab Secrets.

| Setting | Current source | Purpose |
|:--------|:---------------|:--------|
| `RAG_BASE_URL` | Hard-coded in notebook | Base URL for the external RAG service |
| `RAG_API_KEY` | Colab `userdata` | API key sent to the RAG service |
| `SEVERITY_URL` | Hard-coded in notebook | Base URL for the external ML severity service |
| SQL connection | Runtime-provided | Connection used by the global `conn` object |
| `get_db_connection()` | Runtime-provided helper | Creates/returns a database connection for the drug-profile route |

### Local secret configuration

For a non-Colab environment, replace the Colab-specific lookup:

```python
from google.colab import userdata
RAG_API_KEY = userdata.get("RAG_API_KEY")
```

with an environment-variable lookup:

```python
import os
RAG_API_KEY = os.getenv("RAG_API_KEY")
```

Set the variable in the process environment before starting the application. Do not commit API keys, database credentials, access tokens, or connection strings to the repository.

> [!NOTE]
> Moving hard-coded service URLs into environment variables is recommended before deployment. The notebook currently defines them directly in code.

---

## 📦 Dependencies

The backend README lists the following Python dependencies:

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

```bash
pip install flask flask-cors sqlalchemy pyodbc python-dotenv requests azure-identity azure-core
```

### System requirement: ODBC Driver 18

The SQL Server connection uses `pyodbc`, which requires a compatible Microsoft SQL Server ODBC driver.

- **Ubuntu / Debian:** [Microsoft ODBC Driver for SQL Server installation guide](https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server)
- **Windows / macOS:** install the supported Microsoft ODBC Driver for SQL Server release for your operating system.

The exact Azure SQL authentication and connection-string setup must match the credentials and identity available in the runtime.

---

## 🔐 CORS and Security Considerations

The notebook configures Flask-CORS for wildcard origins and also adds wildcard CORS response headers in an `after_request` hook.

This is permissive development behavior, not a production security policy. Before deployment:

- Restrict allowed origins to the actual frontend domains.
- Limit allowed headers and HTTP methods to what the client requires.
- Keep the RAG API key and database credentials on the server side.
- Move hard-coded service URLs and secrets into environment-based configuration.
- Add appropriate authentication and rate limiting if the API is exposed publicly.
- Avoid returning internal exception details to public clients.

---

## ⚠️ Known Limitations

- **Notebook-based implementation:** the Flask app is in `backend_code.ipynb`; `main.py` is currently empty.
- **Runtime-supplied database connection:** `conn` and `get_db_connection()` are referenced but are not defined in the notebook cells shown for this API.
- **Colab-specific secret access:** the notebook imports `google.colab.userdata`; this must be adapted for non-Colab environments.
- **Hard-coded service URLs:** RAG and ML base URLs are currently declared in notebook code.
- **External service dependency:** RAG answers and severity predictions depend on separately hosted services.
- **Permissive CORS:** wildcard headers/origins should be restricted before production use.
- **Basic drug profile:** the profile endpoint currently returns a basic description and an empty `effects` array; it is not a comprehensive drug safety profile.
- **Schema inconsistency:** the drug-profile query uses `dim_drug` without the `dw.` prefix, while other queries use `dw.dim_drug`.
- **No root health route:** the notebook does not currently define `GET /`.
- **No production server configuration:** the notebook uses Werkzeug's development server helper in a background thread; a production WSGI setup is not included.
- **Observational data:** warehouse aggregates describe reported cases and are not estimates of incidence or proof of causation.

---

## 🧪 Example Local API Checks

After the Flask application is running and reachable at the chosen host:

```bash
# List drugs
curl http://127.0.0.1:5000/api/drugs

# Search for a drug
curl "http://127.0.0.1:5000/api/drugs/search?name=ibuprofen"

# Dashboard aggregates
curl http://127.0.0.1:5000/api/dashboard

# RAG service health
curl http://127.0.0.1:5000/api/rag/health

# ML service health
curl http://127.0.0.1:5000/api/ml/health
```

Example POST request for RAG chat:

```bash
curl -X POST http://127.0.0.1:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"What are common side effects of ibuprofen?"}'
```

These commands assume the backend runtime, database dependencies, and external services are configured and reachable.

---

## 📖 Related Documentation

| Resource | Description |
|:---------|:------------|
| [Main project documentation](../../README.md) | Overall project scope, architecture, and team |
| [Web application](../README.md) | Frontend/backend overview and integration boundaries |
| [Frontend documentation](../frontend/README.md) | Frontend structure and API integration notes |
| [Data Engineering](../../data-engineering/README.md) | Data ingestion, transformation, and warehouse pipeline |
| [Machine Learning](../../machine-learning/README.md) | Severity model documentation |
| [RAG](../../rag/README.md) | Retrieval service documentation |

---

<div align="center">

<sub>© 2026 Curelytics · Drug Safety Intelligence · Observational adverse-event data does not establish causation.</sub>

</div>
