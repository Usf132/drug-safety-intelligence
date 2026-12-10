# Drug Safety Backend API

A Flask-based backend for the **Drug Safety Data Warehouse** project. It exposes REST endpoints for drug data, dashboard analytics, RAG-powered chat, and ML severity prediction, backed by an Azure SQL Server data warehouse.

---

## Live Demo

**Frontend (Curelytics Dashboard):** [https://long-forest-631d.randamosallem.workers.dev/](https://long-forest-631d.randamosallem.workers.dev/)

The frontend, **CURELYTICS — Drug Safety Intelligence**, consumes this API to display drug safety signals, adverse-effect trends, risk distribution, and top active ingredients.

> **Disclaimer:** A safety signal indicates a potential safety concern. It does not establish a causal relationship between a substance and an adverse effect. This platform is not intended for clinical decision-making.

---

## Features

- **Drug endpoints** — list, search, and fetch drug profiles
- **Dashboard analytics** — KPIs, trends, top drugs/reactions, and demographic distributions
- **RAG chat** — proxy to an external Retrieval-Augmented Generation service
- **ML severity prediction** — single and batch prediction via an external model service
- **SQL Server connectivity** — Azure SQL via `pyodbc` with token-based auth
- **CORS-enabled** — ready to serve a frontend from any origin

---

## Project Structure

```
.
├── hh.ipynb          # Main notebook (Flask app + endpoints)
└── README.md
```

The notebook is organized into the following sections:

| # | Section | Description |
|---|---------|-------------|
| 1 | Imports & App Setup | Flask app initialization and CORS config |
| 2 | RAG Integration | `/api/rag/health`, `/api/chat` |
| 3 | Database Helpers | `serialize_value`, `execute_query` |
| 4 | Drug Endpoints | `/api/drugs`, `/api/drugs/search`, `/api/drug/<name>` |
| 5 | Dashboard Analytics | `/api/dashboard` |
| 6 | CORS Response Headers | `after_request` hook |
| 7 | ML Severity Model Integration | `/api/ml/health`, `/api/predict`, `/api/predict/batch` |
| 8 | Background Server | `FlaskServerThread` for notebook use |

---

## API Endpoints

### Drugs

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/drugs` | List the first 100 drugs |
| `GET` | `/api/drugs/search?name=<term>` | Search drugs by name |
| `GET` | `/api/drug/<drug_name>` | Get a single drug profile |

### Dashboard

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/dashboard` | Aggregated KPIs and distributions |

### RAG

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/rag/health` | Health check for the RAG service |
| `POST` | `/api/chat` | Ask a question via the RAG service |

**Request body:**
```json
{ "question": "What are common side effects of ibuprofen?" }
```

### ML Severity

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/ml/health` | Health check for the ML service |
| `POST` | `/api/predict` | Predict severity for one report |
| `POST` | `/api/predict/batch` | Predict severity for up to 1000 reports |

**Single prediction request:**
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

**Batch prediction request:**
```json
{
  "reports": [ { "...": "..." }, { "...": "..." } ]
}
```

---

## Requirements

```
flask
flask-cors
sqlalchemy
pyodbc
python-dotenv
requests
azure-identity
azure-core
```

Install with:

```bash
pip install flask flask-cors sqlalchemy pyodbc python-dotenv requests azure-identity azure-core
```

### System dependency

The ODBC Driver 18 for SQL Server is required for `pyodbc`:

- **Ubuntu/Debian:** follow the [Microsoft install guide](https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server)
- **Windows/macOS:** download from Microsoft

---

## Configuration

| Variable | Where | Description |
|----------|-------|-------------|
| `RAG_API_KEY` | Colab `userdata` or env var | API key for the RAG service |
| `SEVERITY_URL` | in code | Base URL of the ML severity service |
| `RAG_BASE_URL` | in code | Base URL of the RAG service |

For a local run (outside Colab), replace `userdata.get("RAG_API_KEY")` with:

```python
import os
RAG_API_KEY = os.getenv("RAG_API_KEY")
```

---

## Running

### In a notebook (recommended)

The app is started in a background thread:

```python
server_thread = FlaskServerThread(app)
server_thread.start()
```

The API will be available at `http://127.0.0.1:5000`.

### As a standalone app

Extract the cells into a `app.py` file and add:

```python
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
```

---

## Data Warehouse Schema (used by the API)

The API reads from the `dw` schema:

- `dw.dim_drug` — drug dimension
- `dw.dim_case` — case dimension
- `dw.dim_patient` — patient dimension
- `dw.dim_reaction` — reaction dimension
- `dw.dim_date` — date dimension
- `dw.fact_drug_safety` — main fact table

---

## Notes

- `get_db_connection()` and the global `conn` object are expected to be defined in the runtime environment before calling the DB-backed endpoints.
- The RAG and ML services are external dependencies; their health endpoints are exposed for monitoring.
- `FlaskServerThread` is intended for notebook environments. For production, use a WSGI server (e.g., `gunicorn`).

---

## License

This project is part of the Drug Safety Data Warehouse coursework.
