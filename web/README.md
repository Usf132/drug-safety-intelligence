# Curelytics Web Application

The `web/` directory contains the browser-facing application layer of **Curelytics — Drug Safety Intelligence Platform**. It brings together a static HTML/CSS/JavaScript frontend and a Flask API integration layer that connects the user interface to the Azure SQL Drug Safety Data Warehouse and separately hosted RAG and ML services.

> [!IMPORTANT]
> **Repository scope:** The current `web/` tree contains one frontend implementation directly under `web/frontend/` and one backend implementation under `web/backend/`. The frontend API client is configured to call a Flask API, while the Flask application itself is maintained in a Jupyter notebook. The tracked `web/backend/main.py` is empty; it is not a standalone application entry point.

> [!WARNING]
> **Drug-safety interpretation:** Spontaneous adverse-event reports are observational. Report counts, co-occurrence patterns, and model outputs do not establish causation, population incidence, or an individual patient's risk. Curelytics is intended for educational, research, and exploratory data analysis—not diagnosis, treatment, or clinical decision-making.

---

## 📚 Contents

| Area | Description |
|:-----|:------------|
| [Overview](#-overview) | Web application responsibilities and technology stack |
| [Architecture](#-architecture) | Frontend, Flask API, Azure SQL, RAG, and ML request flow |
| [Project Structure](#-project-structure) | Current files and directories in `web/` |
| [Frontend](#-frontend-application) | Pages, shared assets, and API client |
| [Backend](#-backend-api) | Flask routes, data access, and external service proxies |
| [Integration Contract](#-frontendbackend-integration) | How browser requests map to backend endpoints |
| [Data Warehouse](#-data-warehouse-integration) | Tables and dashboard aggregations |
| [Getting Started](#-getting-started) | Frontend and backend setup paths |
| [Configuration](#-configuration) | API URL, timeouts, credentials, and runtime requirements |
| [Security](#-security-considerations) | CORS, credentials, transport, and data handling |
| [Limitations](#-known-limitations) | Current implementation gaps and operational constraints |
| [Troubleshooting](#-troubleshooting) | Common integration problems |
| [Related Documentation](#-related-documentation) | Frontend, backend, ML, RAG, and project references |

---

## 🎯 Overview

Curelytics Web is the presentation and API-integration layer of the Drug Safety Intelligence Platform. It provides a browser interface for searching active ingredients, exploring reported adverse effects, visualizing curated drug-safety data, asking evidence-related questions, and requesting an exploratory severity-model prediction.

The web application is divided into two main parts:

| Component | Location | Responsibility |
|:----------|:---------|:----------------|
| **Frontend** | `web/frontend/` | Static multi-page interface, user interactions, charts, and browser-side API client |
| **Backend** | `web/backend/` | Flask REST API, Azure SQL queries, and proxy calls to external RAG and ML services |

### Technology Stack

| Layer | Technology |
|:------|:-----------|
| Frontend markup | HTML5 |
| Frontend styling | CSS3 |
| Frontend programming | Vanilla JavaScript (ES6+) |
| Responsive UI | Bootstrap 5.3.3 |
| Icons | Bootstrap Icons 1.11.3 |
| Charts | Chart.js |
| Browser networking | Fetch API · JSON · AbortController |
| Backend language | Python |
| API framework | Flask · Flask-CORS |
| Database | Azure SQL / Microsoft SQL Server |
| Database driver | `pyodbc` |
| HTTP service calls | `requests` |
| Azure libraries | Azure Identity · Azure Core |
| External intelligence | Hosted RAG API · hosted ML severity API |
| Backend development runtime | Google Colab / Jupyter notebook |
| Frontend development server | VS Code Live Server or Python HTTP server |

The checked-in frontend does not require React, Node.js, npm, a bundler, or a frontend compilation step.

---

## 🧱 Architecture

### Integrated request flow

```mermaid
flowchart LR
    USER["User / Browser"] --> FE["Curelytics Frontend<br/>HTML · CSS · JavaScript"]
    FE --> CLIENT["CurelyticsAPI<br/>assets/js/api.js"]
    CLIENT -->|"HTTP / JSON"| FLASK["Flask REST API"]
    FLASK -->|"SQL queries"| SQL[("Azure SQL<br/>Drug Safety Warehouse")]
    FLASK -->|"Question + API key"| RAG["External RAG Service"]
    FLASK -->|"Prediction payload"| ML["External Severity Model API"]
    SQL --> FLASK
    RAG --> FLASK
    ML --> FLASK
    FLASK -->|"JSON response"| CLIENT
    CLIENT --> FE
    FE --> USER
```

### Component boundaries

| Component | What it does | What it does not do |
|:----------|:-------------|:--------------------|
| **Frontend** | Renders pages, collects user input, calls the API, maps responses, and draws charts | Does not query Azure SQL directly or hold server credentials |
| **Flask backend** | Exposes routes, performs database queries, validates selected payload fields, and forwards requests | Does not implement the RAG retrieval pipeline or train/load the ML model |
| **Azure SQL** | Stores the curated dimensional model queried by the backend | Does not serve browser requests directly |
| **RAG service** | Runs the separately hosted retrieval/question-answering workflow | Is not implemented inside `web/backend/` |
| **ML service** | Runs the separately hosted severity prediction model | Is not trained or deployed by the Flask proxy code in `web/backend/` |

The frontend and backend must both be configured and reachable for integrated API behavior. Opening the frontend alone does not start the Flask application, database, RAG service, or ML service.

---

## 📁 Project Structure

```text
web/
├── README.md
│
├── frontend/
│   ├── README.md
│   ├── index.html
│   ├── drug-explorer.html
│   ├── intelligence.html
│   ├── analytics.html
│   ├── about.html
│   ├── team.html
│   │
│   └── assets/
│       ├── css/
│       │   ├── global.css
│       │   ├── index.css
│       │   ├── drug-explorer.css
│       │   ├── intelligence.css
│       │   ├── analytics.css
│       │   ├── about.css
│       │   └── team.css
│       │
│       ├── js/
│       │   ├── api.js
│       │   ├── main.js
│       │   ├── dashboard.js
│       │   ├── explorer.js
│       │   ├── intelligence.js
│       │   └── analytics.js
│       │
│       └── images/
│           ├── curelytics-logo.png
│           ├── curelytics-brand-banner.jpg
│           └── team/
│               ├── member-1.jpg
│               ├── member-2.jpg
│               ├── member-3.jpg
│               ├── member-4.jpg
│               └── member-5.jpg
│
└── backend/
    ├── README.md
    ├── backend_code.ipynb
    └── main.py
```

> [!NOTE]
> The team image files currently exist as empty placeholders in the repository. Replace them with approved images before publishing the team page.

---

## 🖥️ Frontend Application

**Location:** [`frontend/`](frontend/)

The frontend is a six-page static application. Its shared navigation is injected by `assets/js/main.js`, while page-specific scripts load and render data through the `CurelyticsAPI` interface defined in `assets/js/api.js`.

### Application Pages

| Page | File | Main content and behavior |
|:-----|:-----|:--------------------------|
| **Dashboard** | `index.html` | KPI cards, monthly report trend, risk distribution, top active ingredients, and a searchable signal-table area |
| **Drug Explorer** | `drug-explorer.html` | Active-ingredient search, loading/empty/not-found states, ingredient profile, and reported adverse-effect list |
| **AI Intelligence** | `intelligence.html` | RAG chat assistant, suggested prompts, conversation reset, ingredient selector, and ML severity prediction output |
| **Analytics** | `analytics.html` | Summary KPIs, trend chart, seriousness distribution, ingredient comparison, adverse-effect categories, and filter controls |
| **About** | `about.html` | Project overview, objectives, architecture illustration, features, technology stack, and safety disclaimer |
| **Our Team** | `team.html` | Five contributor cards with photo, role, biography, and LinkedIn placeholders |

### Frontend asset responsibilities

| File / directory | Responsibility |
|:-----------------|:---------------|
| `assets/css/global.css` | Shared typography, page base, navigation, footer, and shared animation utilities |
| `assets/css/<page>.css` | Page-specific layout, cards, charts, forms, and responsive styling |
| `assets/js/api.js` | API base URL, HTTP helper, timeout handling, response parsing, data normalization, dashboard cache, and RAG/ML requests |
| `assets/js/main.js` | Shared navigation rendering, active link handling, and demo-mode status label |
| `assets/js/dashboard.js` | Dashboard loading, KPI rendering, charts, and signal-table filtering |
| `assets/js/explorer.js` | Ingredient search states and profile rendering |
| `assets/js/intelligence.js` | RAG chat interaction and ML prediction workflow |
| `assets/js/analytics.js` | Analytics data loading, filter controls, and Chart.js rendering |
| `assets/images/` | Brand identity and team image assets |

For implementation details, see [Frontend README](frontend/README.md).

---

## ⚙️ Backend API

**Location:** [`backend/`](backend/)

The backend is a Flask REST API implementation stored in `backend_code.ipynb`. It provides browser-facing routes for drug lookup and dashboard queries and forwards RAG and ML requests to separately hosted services.

### Current backend files

| File | Purpose | Current status |
|:-----|:--------|:---------------|
| `backend_code.ipynb` | Flask app, routes, SQL helpers, external-service proxies, and notebook server thread | Contains the current implementation |
| `main.py` | Potential standalone Python entry point | Empty in the current repository |
| `README.md` | Endpoint, setup, configuration, and limitations documentation | Backend reference |

### API endpoint reference

All endpoints below are defined in the Flask notebook, except the root endpoint, which is intentionally marked as not implemented.

| Group | Method | Endpoint | Purpose |
|:------|:------:|:--------|:--------|
| Health | `GET` | `/` | Not implemented in the current notebook |
| Drugs | `GET` | `/api/drugs` | Return up to 100 drug dimension rows |
| Drugs | `GET` | `/api/drugs/search?name=<term>` | Search drug names and normalized names |
| Drugs | `GET` | `/api/drug/<drug_name>` | Return a basic drug profile |
| Dashboard | `GET` | `/api/dashboard` | Return KPIs, monthly trend, top drugs/reactions, and distributions |
| RAG | `GET` | `/api/rag/health` | Check the external RAG service |
| RAG | `POST` | `/api/chat` | Forward a question to the RAG service |
| ML | `GET` | `/api/ml/health` | Check the external severity service |
| ML | `POST` | `/api/predict` | Forward one report for severity prediction |
| ML | `POST` | `/api/predict/batch` | Forward up to 1,000 report objects for prediction |

**Important:** The current notebook does not define `GET /`. The frontend has a `health()` wrapper that attempts this path, but it must not be treated as an available route until the backend adds it.

The backend does not contain the RAG retrieval algorithm or ML model implementation. For complete request schemas, response behavior, SQL details, and setup instructions, see [Backend README](backend/README.md).

---

## 🔄 Frontend/Backend Integration

### API client design

The frontend page scripts do not each implement their own HTTP requests. They call methods exposed by `window.CurelyticsAPI`, which centralizes:

- Backend base URL and request defaults.
- Fetch requests and JSON/text response parsing.
- Client-side timeouts through `AbortController`.
- HTTP error handling with `error.status`.
- Dashboard request caching for 60 seconds.
- Drug and reaction response normalization.
- Calls to the Flask RAG and ML proxy endpoints.

### Frontend operation mapping

| Frontend method | HTTP request | Backend purpose |
|:----------------|:-------------|:----------------|
| `dashboardSummary()` | `GET /api/dashboard` | Map KPI values into the four dashboard cards |
| `trends()` | `GET /api/dashboard` | Read the monthly report series |
| `topIngredients()` | `GET /api/dashboard` | Read the `top_drugs` aggregation |
| `searchIngredients(query)` | `GET /api/drugs/search?name=...` or `GET /api/drugs` | Search or list active ingredients |
| `ingredientProfile(name)` | Drug search followed by `GET /api/drug/<drug_name>` | Find a drug and retrieve its basic profile |
| `analytics()` | `GET /api/dashboard` | Map dashboard aggregates to analytics charts |
| `latestPrediction(ingredient)` | `POST /api/predict` | Request an exploratory severity prediction |
| `ragHealth()` | `GET /api/rag/health` | Check RAG availability through Flask |
| `ask(question)` | `POST /api/chat` | Send a user question to the RAG service through Flask |
| `health()` | `GET /` | Wrapper exists in frontend; route is not implemented by current Flask notebook |

### Dashboard data mapping

The frontend maps selected fields from `/api/dashboard`:

| Backend response field | Frontend use |
|:-----------------------|:-------------|
| `kpis.total_drugs` | Ingredient total |
| `kpis.total_reports` | Report total |
| `kpis.serious_reports` | Current summary signal/high-risk card mapping |
| `kpis.total_reactions` | Adverse-effect/reaction total |
| `kpis.non_serious_reports` | Non-serious side of the analytics distribution |
| `monthly_trend` | Monthly report chart |
| `top_drugs` | Top ingredient list/comparison chart |
| `top_reactions` | Adverse-reaction category chart |

### Drug search and profile flow

1. The user enters an active-ingredient name in Drug Explorer.
2. `searchIngredients()` calls the drug search endpoint, or the list endpoint when the query is empty.
3. The client normalizes the returned records and prefers an exact name match.
4. `ingredientProfile()` requests the selected drug's profile.
5. The page renders the returned profile fields and any associated effects.

The current backend profile endpoint returns `effects: []`, so a populated effect list is not available through this route until the backend response is extended.

### RAG chat flow

1. The user submits a question in AI Intelligence.
2. `ask()` sends `POST /api/chat` with a JSON `question` field.
3. Flask forwards the request to the external RAG `/ask` endpoint using the server-side API key.
4. The frontend displays the returned `answer` as text.

The chat UI prevents concurrent sends and ignores a late response from a chat session that has already been cleared.

### ML prediction flow

1. The user selects an ingredient.
2. `latestPrediction()` creates an example report payload and calls `POST /api/predict`.
3. Flask forwards the payload to the external severity service.
4. The frontend maps values such as `severe_probability`, `threshold`, `risk_tier`, `predicted_severe`, and `unseen_values` into a score, category, and explanatory text.

> [!WARNING]
> The current frontend prediction helper submits a fixed example profile (age 55, sex `F`, reaction `Headache`) together with the selected ingredient. It is not a patient-specific calculation or an analysis of data entered by the user.

---

## 🗄️ Data Warehouse Integration

The backend's database-backed routes query the Azure SQL `dw` schema.

| Table | Role in the web application |
|:------|:----------------------------|
| `dw.dim_drug` | Drug names, normalized names, identifiers, class, route, dose form, and status |
| `dw.dim_case` | Case/report attributes, including seriousness and patient key |
| `dw.dim_patient` | Patient/report attributes such as age, sex, and occurrence country |
| `dw.dim_reaction` | Reported reaction terms |
| `dw.dim_date` | Date attributes used for monthly trend grouping |
| `dw.fact_drug_safety` | Fact rows used to count distinct cases and aggregate drug/reaction reports |

### Dashboard aggregations

The `/api/dashboard` route aggregates warehouse data into:

- Distinct report/case count.
- Distinct drugs and reactions in the fact table.
- Serious, non-serious, and unknown case counts.
- Monthly report counts using the FDA date relationship.
- Top 10 drugs and top 10 reactions by distinct report count.
- Age-band, gender, and occurrence-country distributions.

The reported values describe records available in the curated reporting warehouse. They are not population incidence rates, causal estimates, or an individual patient's risk.

---

## 🔗 External Service Integrations

### Retrieval-Augmented Generation (RAG)

The Flask backend forwards user questions to a separately hosted RAG service. It uses the service's `/ask` endpoint and sends the `RAG_API_KEY` in the `X-API-Key` header. The backend also exposes `/api/rag/health` to check the external `/health` endpoint.

RAG retrieval and evidence processing are outside `web/backend/`. See the [RAG documentation](../rag/README.md).

### ML severity prediction

The Flask backend forwards single and batch prediction requests to a separately hosted severity model API through `/predict` and `/predict/batch`. The frontend and Flask proxy do not train the model.

The score is an exploratory model output based on the model's defined report-level target. It is not a clinical diagnosis, treatment recommendation, causal finding, or patient-specific risk estimate. See the [Machine Learning documentation](../machine-learning/README.md).

---

## 🚀 Getting Started

The frontend and backend run independently. Start the frontend for the interface; start and configure the backend separately when live API integration is needed.

### 1. Run the frontend

**Prerequisites:** A modern browser and either VS Code Live Server or Python.

**Option A — VS Code Live Server**

1. Open `web/frontend/` in Visual Studio Code.
2. Install the Live Server extension if needed.
3. Open `index.html`.
4. Right-click and select **Open with Live Server**.

**Option B — Python static server**

From the repository root:

```bash
cd web/frontend
python -m http.server 5501
```

Open `http://localhost:5501` in the browser.

Bootstrap, Bootstrap Icons, and Chart.js are loaded through public CDNs, so the page needs network access for these assets. No frontend package installation or build step is required.

### 2. Run the Flask backend notebook

The current Flask implementation is in `web/backend/backend_code.ipynb` and is documented for a Google Colab/Jupyter-oriented runtime.

1. Open the notebook in Google Colab or a compatible Jupyter environment.
2. Install the Python dependencies listed in [Backend README](backend/README.md).
3. Configure Azure SQL connectivity and provide the runtime objects/helpers expected by the notebook (`conn` and `get_db_connection()`).
4. Configure the Colab secret `RAG_API_KEY` or adapt the notebook to use a secure environment-variable source.
5. Execute notebook cells in order.
6. Start the server using the notebook's final server-thread cell.

```python
server_thread = FlaskServerThread(app)
server_thread.start()
```

The notebook server binds to `0.0.0.0` on port `5000` by default. A browser outside that runtime needs a separately configured tunnel or deployment host. The notebook does not configure a public tunnel itself.

To stop the background server:

```python
server_thread.stop()
```

`web/backend/main.py` is empty, so `python web/backend/main.py` does not launch the notebook application.

### 3. Connect the frontend to the backend

Edit `API_BASE_URL` near the top of `web/frontend/assets/js/api.js` to the backend URL accessible from the browser.

```javascript
const API_BASE_URL = "http://127.0.0.1:5000";
```

Use the actual URL for the environment you run. A local browser can use the local host only when the backend runs on the same machine. For Colab or remote hosting, use the externally reachable URL provided by that environment.

Then verify:

1. The Flask process is running.
2. The configured API host is reachable from the browser.
3. Flask CORS permits the frontend origin.
4. Azure SQL authentication and network access work from the backend runtime.
5. The external RAG and ML services respond to the backend.
6. Browser Developer Tools → Network shows successful requests for `/api/dashboard`, `/api/drugs`, `/api/chat`, and `/api/predict` as applicable.

---

## ⚙️ Configuration

### Frontend API URL and timeouts

The current `web/frontend/assets/js/api.js` contains an environment-specific ngrok URL. Replace it for local, staging, or production use.

| Setting | Current value | Purpose |
|:--------|:-------------|:--------|
| `API_BASE_URL` | `https://refocus-occupancy-clubbing.ngrok-free.dev` | Flask backend base URL in the checked-in frontend |
| `DEFAULT_TIMEOUT_MS` | `60000` | Timeout for standard API calls |
| `RAG_TIMEOUT_MS` | `100000` | Longer timeout for RAG chat requests |
| `DASHBOARD_CACHE_MS` | `60000` | Reuse dashboard request promise for one minute |

The dashboard cache is cleared when its request fails, allowing a later call to retry.

### Backend runtime configuration

The notebook currently contains hard-coded external service URLs and retrieves the RAG key using Google Colab `userdata`. SQL connection setup and helper objects are expected to be supplied by the notebook runtime. Review [Backend README](backend/README.md) for the exact current settings and setup requirements.

Do not place API keys, Azure credentials, or database connection strings in `assets/js/api.js`. All secrets must remain server-side.

---

## 📦 Backend Dependencies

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

Install with:

```bash
pip install flask flask-cors sqlalchemy pyodbc python-dotenv requests azure-identity azure-core
```

The `pyodbc` integration also requires a compatible Microsoft SQL Server ODBC driver, such as ODBC Driver 18, on the backend host. Follow the [Microsoft ODBC Driver installation guide](https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server) for the target operating system.

---

## 🔐 Security Considerations

- **CORS:** The notebook currently uses permissive wildcard CORS behavior. Restrict allowed origins, headers, and methods before exposing the API publicly.
- **Secrets:** Keep RAG keys, Azure credentials, and SQL connection details on the backend. Never embed them in frontend JavaScript.
- **Transport:** Use HTTPS for deployed frontend and API endpoints.
- **API exposure:** Add authentication and rate limiting when the service is made publicly accessible.
- **Error handling:** Avoid exposing internal exception details or infrastructure information to untrusted clients.
- **Browser output:** Treat external API responses as untrusted. The RAG chat display uses `textContent` for answer text.
- **Patient data:** Do not use the demo prediction flow to process identifiable patient information.
- **Clinical interpretation:** Report frequencies and model scores must not be presented as incidence, causation, or clinical risk.

---

## ⚠️ Known Limitations

- **Notebook-based backend:** The Flask implementation lives in `backend_code.ipynb`; `main.py` is empty, so a standalone Python entry point is not currently packaged.
- **Runtime-supplied SQL connection:** `conn` and `get_db_connection()` must be provided by the notebook runtime before database routes can work.
- **Environment-specific API host:** The frontend has a hard-coded ngrok URL that can expire or change.
- **Missing root health route:** `CurelyticsAPI.health()` calls `GET /`, but the Flask notebook does not define that route.
- **No signal-list API integration:** `CurelyticsAPI.signals()` currently returns an empty array, leaving the Dashboard signal table and signal-derived risk chart without rows.
- **Basic drug profile:** The backend's profile endpoint returns an empty `effects` array, so detailed adverse-effect lists are not populated by that route.
- **Illustrative ML input:** The frontend prediction method uses a fixed sample profile instead of user-provided report data.
- **Analytics filters:** The analytics page exposes period and ingredient filters, but the current API client maps the full dashboard response and does not apply those filter values to server-side queries.
- **Dashboard status label:** The shared navigation code does not perform a live backend health probe; its label should not be interpreted as proof of API availability.
- **CORS policy:** Wildcard CORS must be restricted before production deployment.
- **External service dependency:** Chat and predictions require independently hosted RAG and ML endpoints to be available.
- **Placeholder team assets:** The five tracked team image files are empty; team details and LinkedIn links are placeholders.
- **No production deployment package:** A production WSGI configuration, deployment manifest, and complete environment-based configuration are not included in this web directory.

---

## 🛠️ Troubleshooting

| Symptom | Likely cause | What to check |
|:--------|:-------------|:--------------|
| Frontend page does not load styling or icons | CDN unavailable or no internet access | Check CDN requests in browser Developer Tools |
| API requests fail with network errors | Backend stopped, URL incorrect, or ngrok URL expired | Confirm backend status and update `API_BASE_URL` |
| Browser reports CORS error | Flask CORS policy does not allow the frontend origin | Add the correct frontend origin to backend CORS configuration |
| Dashboard KPIs fail to load | `/api/dashboard` failed or SQL connection is unavailable | Inspect Network response, notebook output, and Azure SQL connectivity |
| Drug search returns no data | Search term not present, database unavailable, or query/schema issue | Test `/api/drugs` and `/api/drugs/search?name=...` directly |
| Drug profile has no effects | Current backend returns `effects: []` | Extend profile endpoint and frontend response mapping |
| Dashboard signal table is empty | `signals()` currently returns `[]` | Implement a backend signal endpoint and map it in `api.js` |
| RAG chat times out or fails | RAG service unavailable, key missing, or slow retrieval | Check `/api/rag/health`, backend logs, and RAG service |
| ML prediction fails | ML service unavailable or request/response schema mismatch | Check `/api/ml/health` and `/api/predict` |
| `GET /` returns 404 | Root health route is not implemented | Use `/api/rag/health` or `/api/ml/health` for their respective service checks |

---

## 📖 Related Documentation

| Resource | Description |
|:---------|:------------|
| [Main project documentation](../README.md) | Overall project scope, goals, architecture, and team |
| [Data Engineering](../data-engineering/README.md) | Data ingestion, transformation, and warehouse layers |
| [Machine Learning](../machine-learning/README.md) | Severity model, target definition, evaluation, and limitations |
| [RAG](../rag/README.md) | Retrieval service, evidence sources, API, and tests |
| [Frontend](frontend/README.md) | Frontend pages, assets, API client, and browser integration |
| [Backend](backend/README.md) | Flask routes, Azure SQL access, configuration, and external service proxies |

---

<div align="center">

<sub>© 2026 Curelytics · Drug Safety Intelligence · Observational adverse-event data does not establish causation.</sub>

</div>
