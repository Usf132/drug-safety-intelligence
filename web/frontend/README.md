# Curelytics Frontend Application

The `web/frontend/` directory contains the browser-based user interface for **Curelytics — Drug Safety Intelligence**, a web application for exploring active ingredients, reviewing adverse-event reporting patterns, and visualizing drug-safety data.

The current frontend is built with **HTML5, CSS3, and Vanilla JavaScript**. It uses Bootstrap for responsive layout and components, Bootstrap Icons for interface icons, and Chart.js for data visualizations. A shared `CurelyticsAPI` layer separates page rendering from data access and connects the interface to the Flask backend documented in [`../backend/README.md`](../backend/README.md).

> [!IMPORTANT]
> **Integration status:** The `web/frontend/` version documented here is the API-connected frontend implementation. Its `assets/js/api.js` currently points to a configured ngrok URL and calls the Flask API. This is separate from any frontend demo copy that may use local mock data. Confirm the configured API host and service availability before expecting live results.

> [!WARNING]
> **Data and safety disclaimer:** Adverse-event reports are observational and do not establish causation, incidence, or an individual patient's risk. The severity model produces an exploratory report-level output, not a patient-specific clinical risk assessment. RAG responses and ML outputs must not be used for diagnosis, treatment, or clinical decision-making.

---

## 📚 Contents

| Area | Description |
|:-----|:------------|
| [Overview](#-overview) | Frontend purpose and technology stack |
| [Application Pages](#-application-pages) | Purpose and content of each page |
| [Project Structure](#-project-structure) | HTML, CSS, JavaScript, and image assets |
| [Frontend Architecture](#-frontend-architecture) | Shared API client and page-level scripts |
| [API Integration](#-api-integration) | Backend routes used by the browser |
| [Getting Started](#-getting-started) | Local setup and run instructions |
| [Configuration](#-configuration) | API host, timeouts, and caching |
| [Known Limitations](#-known-limitations) | Current implementation gaps and integration constraints |

---

## 🎯 Overview

The Curelytics frontend provides a multi-page interface for exploring drug-safety information from the project's curated data warehouse and connected intelligence services.

### Main capabilities

- **Dashboard:** display summary indicators, monthly report trends, ingredient rankings, and safety-signal table area.
- **Drug Explorer:** search for an active ingredient and display its available profile and associated adverse-effect information.
- **AI Intelligence:** submit questions to the external RAG service and request a severity-model prediction through the backend.
- **Analytics:** visualize report trends, seriousness distribution, top ingredients, and adverse-reaction categories.
- **About:** explain the project, objectives, architecture, capabilities, and technologies.
- **Our Team:** display five contributor cards with image and LinkedIn placeholders.

### Technology Stack

| Layer | Technology |
|:------|:-----------|
| Markup | HTML5 |
| Styling | CSS3 |
| Programming | Vanilla JavaScript (ES6+) |
| Responsive layout | Bootstrap 5.3.3 |
| Icons | Bootstrap Icons 1.11.3 |
| Charts | Chart.js |
| HTTP communication | Fetch API |
| API integration | Shared `CurelyticsAPI` client |
| Backend | Flask REST API |
| Data source | Azure SQL Data Warehouse through the backend |
| Intelligence services | External RAG API and ML severity API through Flask |

No React, Node.js build pipeline, npm package installation, or frontend compilation step is required by the current implementation.

---

## 🖥️ Application Pages

The application contains six HTML pages connected through a shared responsive navigation bar.

| Page | File | Main content and behavior |
|:-----|:-----|:--------------------------|
| **Dashboard** | `index.html` | KPI cards, monthly adverse-event report trend, risk distribution chart, top active ingredients, and searchable safety-signal table area |
| **Drug Explorer** | `drug-explorer.html` | Active-ingredient search, loading/empty/not-found states, ingredient profile, and associated adverse-effect list |
| **AI Intelligence** | `intelligence.html` | RAG chat assistant, suggested prompts, chat reset, ingredient selector, and ML severity prediction output |
| **Analytics** | `analytics.html` | Report KPIs, monthly trend, seriousness distribution, ingredient comparison, reaction categories, and period/ingredient filters in the UI |
| **About** | `about.html` | Project overview, problem statement, objectives, architecture illustration, features, technology stack, and safety disclaimer |
| **Our Team** | `team.html` | Five team-member cards with image, role, bio, and LinkedIn placeholders |

### Shared navigation

`assets/js/main.js` injects the navigation bar into the `navbar-container` element on each page, identifies the current page, and applies the active navigation style. It also displays a Demo Data status label when the configured API client sets `CurelyticsAPI.isDemo` to `true`.

---

## 📁 Project Structure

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
        │   ├── index.css
        │   ├── drug-explorer.css
        │   ├── intelligence.css
        │   ├── analytics.css
        │   ├── about.css
        │   └── team.css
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
                ├── member-1.jpg
                ├── member-2.jpg
                ├── member-3.jpg
                ├── member-4.jpg
                └── member-5.jpg
```

### Asset responsibilities

| File or directory | Responsibility |
|:------------------|:---------------|
| `assets/css/global.css` | Shared typography, page base styles, fixed navbar, footer, and shared animation utilities |
| `assets/css/<page>.css` | Page-specific layout, cards, charts, forms, and responsive styling |
| `assets/js/api.js` | Central API client, HTTP handling, response normalization, dashboard caching, and RAG/ML calls |
| `assets/js/main.js` | Shared navbar rendering, active link handling, and API/demo status display |
| `assets/js/dashboard.js` | Dashboard data loading, KPI rendering, charts, and signal-table filtering |
| `assets/js/explorer.js` | Ingredient search interaction and profile rendering |
| `assets/js/intelligence.js` | RAG chat interface and ML prediction workflow |
| `assets/js/analytics.js` | Analytics data loading, filters, and Chart.js rendering |
| `assets/images/` | Brand logo, banner, and team image assets |

---

## 🧩 Frontend Architecture

### Data flow

```mermaid
flowchart TD
    User["User"] --> Page["HTML Page"]
    Page --> Script["Page JavaScript"]
    Script --> Client["CurelyticsAPI · api.js"]
    Client --> Fetch["Fetch API · JSON / HTTP"]
    Fetch --> Flask["Flask Backend"]
    Flask --> SQL[("Azure SQL Data Warehouse")]
    Flask --> RAG["External RAG Service"]
    Flask --> ML["External ML Severity Service"]
    SQL --> Flask
    RAG --> Flask
    ML --> Flask
    Flask --> Fetch
    Fetch --> Client
    Client --> Script
    Script --> UI["Rendered UI / Chart.js"]
```

### Shared API abstraction

The page scripts call methods on `window.CurelyticsAPI` instead of issuing independent `fetch()` requests. The API client is loaded before the page-specific JavaScript on each functional page.

This approach provides a single place to manage:

- Backend base URL and HTTP request defaults.
- Request timeouts and error conversion.
- JSON/text response parsing.
- Dashboard response caching.
- Drug and reaction field normalization.
- Mapping backend response fields into the shape expected by the UI.
- RAG and ML service requests through Flask.

### HTTP request handling

The `apiRequest()` helper:

1. Builds the request URL from `API_BASE_URL` and the requested endpoint.
2. Adds the `ngrok-skip-browser-warning` header used by the current tunnel URL.
3. Uses `AbortController` to enforce a request timeout.
4. Parses JSON responses when the response content type is JSON; otherwise reads text.
5. Throws an `Error` for non-success HTTP responses and attaches the HTTP status to `error.status`.

The page scripts use this status for cases such as a missing ingredient (`404`).

---

## 🔌 API Integration

The current `assets/js/api.js` is configured to call the Flask backend using a base URL declared near the top of the file:

```javascript
const API_BASE_URL = "https://refocus-occupancy-clubbing.ngrok-free.dev";
```

This is a tunnel URL in the checked-in implementation and may change or become unavailable. Update it to the reachable backend host before running the frontend against another environment.

### Backend routes used by the frontend

| Frontend operation | HTTP method | Backend endpoint | Purpose |
|:-------------------|:-----------:|:-----------------|:--------|
| `health()` | `GET` | `/` | General backend health check (the current Flask notebook does not define this route) |
| `dashboardSummary()` | `GET` | `/api/dashboard` | Maps backend KPI fields to frontend summary fields |
| `trends()` | `GET` | `/api/dashboard` | Uses monthly report trend data |
| `topIngredients()` | `GET` | `/api/dashboard` | Uses the `top_drugs` aggregation |
| `searchIngredients(query)` | `GET` | `/api/drugs/search?name=<term>` or `/api/drugs` | Search or list available drugs |
| `ingredientProfile(name)` | `GET` | `/api/drugs/search?name=<term>` then `/api/drug/<drug_name>` | Finds a matching drug and retrieves its basic profile |
| `analytics()` | `GET` | `/api/dashboard` | Maps dashboard aggregates into chart data |
| `latestPrediction(ingredient)` | `POST` | `/api/predict` | Requests a severity prediction using a generated example payload |
| `ragHealth()` | `GET` | `/api/rag/health` | Checks the RAG service through Flask |
| `ask(question)` | `POST` | `/api/chat` | Sends the user's question to the RAG service through Flask |

The API contract and backend implementation are documented in [`../backend/README.md`](../backend/README.md).

### Dashboard response mapping

The frontend uses fields returned by `/api/dashboard`:

| Backend field | Frontend usage |
|:--------------|:---------------|
| `kpis.total_drugs` | Total active ingredients |
| `kpis.total_reports` | Total safety reports |
| `kpis.serious_reports` | Summary signal/high-risk card mapping in current client |
| `kpis.total_reactions` | Total adverse-effect/reaction count |
| `kpis.non_serious_reports` | Non-serious side of the risk distribution |
| `monthly_trend` | Monthly report trend chart |
| `top_drugs` | Top ingredient ranking |
| `top_reactions` | Adverse-reaction category chart |

The frontend currently normalizes drug and reaction records to simple presentation objects. For example, `normalizeDrug()` maps the drug name, class/category, and report count into `{ name, category, reports }`.

### Drug search and profile

The ingredient search flow calls `/api/drugs/search?name=...` when a query is provided, or `/api/drugs` when the query is empty. The client normalizes the returned rows, selects an exact name match when available, and then requests `/api/drug/<drug_name>`.

The current backend profile endpoint returns a basic profile and an empty `effects` array. Therefore the frontend can render the profile shell, but it cannot display a populated adverse-effect list from that endpoint unless the backend contract is extended.

### RAG chat

The AI Intelligence page calls `CurelyticsAPI.ask(question)`, which sends:

```http
POST /api/chat
Content-Type: application/json
```

```json
{
  "question": "What is a safety signal?"
}
```

The page displays the returned `answer` text. While waiting, it displays a pending message; it also prevents simultaneous sends and ignores late responses from a chat session that has already been cleared.

### ML severity prediction

The current client sends a generated example report to `/api/predict` when the user selects an ingredient. The request includes example values such as age, sex, drug name, and a sample reaction. It then maps the model response fields—such as `severe_probability`, `threshold`, `risk_tier`, `predicted_severe`, and `unseen_values`—into a score, category, and explanation for the UI.

> [!NOTE]
> The current prediction request uses a fixed example profile (including age 55, sex `F`, and `Headache`) with the selected ingredient. It is not based on a patient's submitted clinical data and must not be presented as a personalized risk estimate.

---

## 📊 Visualization Layer

Chart.js is used on the Dashboard and Analytics pages.

| Chart | Page | Data source |
|:------|:-----|:------------|
| Monthly adverse-event/report trend | Dashboard and Analytics | `monthly_trend` from `/api/dashboard` |
| Risk/seriousness distribution | Dashboard and Analytics | Serious and non-serious KPI counts in the current client mapping |
| Top active ingredients | Dashboard | `top_drugs` from `/api/dashboard` |
| Ingredient comparison | Analytics | `top_drugs` from `/api/dashboard` |
| Adverse-effect categories | Analytics | `top_reactions` from `/api/dashboard` |

The charts are responsive and render in their canvas containers. The analytics script destroys an existing chart instance before recreating it when filters or data reload.

---

## 🚀 Getting Started

### Prerequisites

- A modern browser (Chrome, Edge, Firefox, or Safari).
- Visual Studio Code or another editor.
- The VS Code Live Server extension, or a simple local HTTP server.
- A reachable Flask backend if live API integration is required.

No frontend build step or package installation is required. Bootstrap, Bootstrap Icons, and Chart.js are loaded from public CDNs by the HTML pages, so an internet connection is required for those external assets.

### Option A — Run with VS Code Live Server

1. Clone or download the repository.
2. Open the `web/frontend/` directory in Visual Studio Code.
3. Install the **Live Server** extension if it is not already installed.
4. Open `index.html`.
5. Right-click the file and select **Open with Live Server**.

### Option B — Run with Python HTTP server

From the repository root:

```bash
cd web/frontend
python -m http.server 5501
```

Open the following URL in your browser:

```text
http://localhost:5501
```

The frontend is static, but using a local HTTP server is recommended instead of opening pages directly through a `file://` URL.

### Start the backend separately

The frontend does not start Flask, Azure SQL, RAG, or the ML service. Follow the backend setup instructions in [`../backend/README.md`](../backend/README.md), then make sure the backend is reachable from the browser and the API base URL is correct.

### Verify the connection

After starting the frontend:

1. Open the browser Developer Tools (`F12`).
2. Select the **Network** tab.
3. Reload the page and inspect requests to the configured API host.
4. Check for CORS errors, failed tunnel requests, HTTP errors, and timeouts.
5. Test a drug search, Dashboard load, RAG question, and ML request separately.

The current frontend navigation contains an API status element, but the checked-in `main.js` does not perform a live connection check to update it. Do not rely on the status label alone as proof that the backend is reachable.

---

## ⚙️ Configuration

### API base URL

Edit the `API_BASE_URL` constant in `assets/js/api.js`:

```javascript
const API_BASE_URL = "http://127.0.0.1:5000";
```

Use the URL that is accessible from the browser. For a hosted or tunneled backend, use that environment's current public URL. Do not commit private tokens or credentials into frontend JavaScript because browser-delivered code is visible to users.

### Request timeouts

The current API client defines:

| Setting | Value | Purpose |
|:--------|------:|:--------|
| `DEFAULT_TIMEOUT_MS` | `60000` (60 seconds) | Standard backend requests |
| `RAG_TIMEOUT_MS` | `100000` (100 seconds) | RAG chat requests |
| `DASHBOARD_CACHE_MS` | `60000` (60 seconds) | Reuse the dashboard request promise for one minute |

The RAG timeout is longer because the backend can wait for the external RAG service. These settings are client-side limits and do not change the timeout configuration of the backend or external services.

### Dashboard caching

`getDashboard()` stores the in-flight/resolved request promise and reuses it while it remains within the 60-second cache interval. If the request fails, the cached entry is cleared so a later call can retry.

---

## 🔐 Security and Data Handling

- Keep external API keys and database credentials in the backend environment, never in frontend JavaScript.
- Use HTTPS for deployed frontend and backend endpoints.
- Restrict backend CORS origins to trusted frontend domains before production deployment.
- Treat API responses and model output as untrusted display content; the chat UI uses `textContent` for the external answer.
- Avoid sending real patient-identifiable information to the demo interface.
- Do not represent spontaneous-report counts as incidence or causal evidence.

---

## ⚠️ Known Limitations

- **Backend host is environment-specific:** `api.js` contains a hard-coded ngrok URL. Tunnel URLs can change, expire, or be unavailable.
- **No root health route in current Flask notebook:** the frontend exposes a `health()` wrapper for `/`, but the backend notebook currently does not define `GET /`.
- **Signals endpoint is not implemented:** `CurelyticsAPI.signals()` currently returns an empty array, so the Dashboard safety-signal table and risk chart do not receive signal records from the API client.
- **Drug profile effects are empty:** the current Flask profile endpoint returns `effects: []`, so a populated adverse-effect profile is not available through that route yet.
- **Prediction request is illustrative:** `latestPrediction()` submits a fixed example profile with the selected drug, not user-specific or patient-specific inputs.
- **Analytics filters are not fully applied:** the UI exposes period and ingredient filters, but the current `analytics()` implementation does not apply those arguments to the `/api/dashboard` response; the displayed aggregates remain the dashboard-wide values.
- **Dashboard risk chart depends on signal rows:** the client builds its High/Medium/Low distribution from `signals()`, which currently returns no rows.
- **Status indicator is not a live health probe:** `main.js` updates the label for demo mode but does not call the backend health endpoint on page load.
- **API response assumptions:** the client expects the backend dashboard and prediction fields to match the names it maps. Contract changes must be reflected in `api.js`.
- **CDN dependency:** Bootstrap, Bootstrap Icons, and Chart.js are loaded from external CDNs.
- **Frontend assets include placeholders:** team card names, roles, biographies, LinkedIn links, and image files need actual contributor content before final publication. The tracked team image files are currently empty placeholders.
- **Clinical interpretation:** report counts, RAG answers, and severity model outputs are exploratory and do not replace professional review.

---

## 🛠️ Troubleshooting

| Symptom | Likely cause | What to check |
|:--------|:-------------|:--------------|
| Requests fail with a network error | Backend is stopped or the configured tunnel URL has expired | Confirm the backend is running and update `API_BASE_URL` |
| Browser reports a CORS error | Backend CORS configuration does not allow the frontend origin | Update Flask-CORS settings for the deployed frontend domain |
| Dashboard values are blank or show an error | `/api/dashboard` failed or the expected response fields changed | Inspect the Network response and Flask logs |
| Drug search returns no results | Search term is absent from `dw.dim_drug`, or the database connection/query failed | Test `/api/drugs` and `/api/drugs/search?name=...` directly |
| Drug profile has no adverse effects | Backend profile currently returns an empty `effects` array | Extend the backend profile endpoint and its response contract |
| Chat does not return an answer | RAG service/API key/network problem or long-running request | Check `/api/rag/health`, backend logs, and RAG service availability |
| ML analysis fails | ML service unavailable or response schema differs | Check `/api/ml/health` and `/api/predict` directly |
| Risk distribution chart is empty | `signals()` currently returns an empty array | Implement a backend signal endpoint and map its response in `api.js` |

---

## 📖 Related Documentation

| Resource | Description |
|:---------|:------------|
| [Main project documentation](../../README.md) | Overall platform scope, architecture, pipeline, and team |
| [Web application](../README.md) | Overview of the frontend/backend layers and their integration |
| [Backend API](../backend/README.md) | Flask endpoints, Azure SQL access, and external service proxies |
| [Data Engineering](../../data-engineering/README.md) | Data ingestion, transformations, and warehouse layers |
| [Machine Learning](../../machine-learning/README.md) | Severity model documentation and intended interpretation |
| [RAG](../../rag/README.md) | Retrieval service, evidence sources, API, and tests |

---

<div align="center">

<sub>© 2026 Curelytics · Drug Safety Intelligence · Observational adverse-event data does not establish causation.</sub>

</div>
