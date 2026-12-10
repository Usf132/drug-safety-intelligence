# Curelytics — Drug Safety Intelligence

Curelytics is a web frontend for exploring pharmaceutical safety data. It lets researchers, pharmacists, healthcare professionals and data analysts browse active ingredients, review reported adverse effects, visualize reporting trends, and view machine-learning severity predictions served by a backend API.

> **Disclaimer:** Curelytics is built for educational, research and data-analysis purposes only. A safety signal or an adverse-event report does **not** establish that a drug caused an event. Model outputs are exploratory, not a diagnosis, and the platform must not be used for clinical decision-making.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [API Contract](#api-contract)
- [Known Limitations](#known-limitations)
- [Team](#team)

---

## Features

| Page | File | What it does |
| --- | --- | --- |
| **Dashboard** | `index.html` | KPI cards (active ingredients, safety reports, high-risk signals, adverse effects), monthly reports trend, risk distribution chart, top active ingredients and a searchable recent-signals table. |
| **Drug Explorer** | `drug-explorer.html` | Search an active ingredient (quick picks: Paracetamol, Ibuprofen, Amoxicillin) and view its profile and associated adverse effects. |
| **AI Intelligence** | `intelligence.html` | A rule-based concept guide (safety signals, adverse events, machine learning) plus an ML panel that requests a severity prediction for a selected ingredient. |
| **Analytics** | `analytics.html` | Charts for reports over time, risk distribution, ingredient comparison and adverse-effect categories, with period and ingredient filters. |
| **About** | `about.html` | Project overview, objectives, planned system architecture and technology stack. |
| **Our Team** | `team.html` | Team member cards. |

The **AI Intelligence** chat assistant is a local, keyword-matched explainer. It is **not** connected to an LLM or a live medical database.

## Tech Stack

- **Frontend:** HTML5, CSS3, vanilla JavaScript (no build step)
- **UI:** [Bootstrap 5.3.3](https://getbootstrap.com/) and [Bootstrap Icons 1.11.3](https://icons.getbootstrap.com/) (via CDN)
- **Charts:** [Chart.js](https://www.chartjs.org/) (via CDN)
- **Backend (separate project, not in this repo):** Python / FastAPI, machine-learning severity model, curated database fed by an ETL pipeline

## Architecture

```
Data sources → ETL pipeline → Database → FastAPI backend ──(REST/JSON)──► Curelytics frontend
                                              │
                                        ML severity model
```

All network access in the frontend goes through a single client, `window.CurelyticsAPI`, defined in `assets/js/api.js`. Page scripts never call `fetch` directly, so the backend can be moved or replaced by changing only that file.

## Project Structure

```
curelytics/
├── index.html              # Dashboard
├── drug-explorer.html      # Drug Explorer
├── intelligence.html       # AI Intelligence
├── analytics.html          # Analytics
├── about.html              # About the project
├── team.html               # Team
└── assets/
    ├── css/
    │   ├── global.css      # Shared styles
    │   └── <page>.css      # Per-page styles
    ├── js/
    │   ├── api.js          # CurelyticsAPI client (all backend calls)
    │   ├── main.js         # Shared navbar + active-link + API status badge
    │   ├── dashboard.js    # Dashboard logic
    │   ├── explorer.js     # Drug Explorer logic
    │   ├── intelligence.js # Concept guide + ML prediction
    │   └── analytics.js    # Analytics charts and filters
    └── images/
        ├── curelytics-logo.png
        ├── curelytics-brand-banner.jpg
        └── team/           # member-1.jpg … member-5.jpg
```

Every page loads `api.js` and `main.js`, plus its own page script. The navbar is injected by `main.js` into `#navbar-container`.

## Getting Started

### Prerequisites

- A modern browser
- Internet access (Bootstrap, Bootstrap Icons and Chart.js load from a CDN)
- A **running Curelytics backend** reachable at the URL configured in `api.js` (see [Configuration](#configuration))

### Run locally

**Option A — VS Code Live Server**

1. Open the `curelytics` folder in Visual Studio Code.
2. Install the **Live Server** extension.
3. Right-click `index.html` and choose **Open with Live Server**.

**Option B — Python static server**

```bash
cd curelytics
python -m http.server 5501
# open http://localhost:5501
```

No install or build step is required.

## Configuration

The backend address is set at the top of `assets/js/api.js`:

```js
const API_BASE_URL = "https://<your-backend-host>";
```

Replace it with the URL of your running backend (for local development, e.g. `http://localhost:8000`). Requests include the `ngrok-skip-browser-warning` header so the app also works when the backend is exposed through an ngrok tunnel.

The backend must allow cross-origin requests (CORS) from the origin serving the frontend.

## API Contract

The frontend expects these endpoints:

| Method | Endpoint | Used for |
| --- | --- | --- |
| `GET` | `/` | Health check |
| `GET` | `/api/dashboard` | KPIs (`kpis`), monthly trend (`monthly_trend`), top reactions (`top_reactions`) |
| `GET` | `/api/drugs` | List of drugs |
| `GET` | `/api/drugs/search?name=<query>` | Search drugs by name |
| `POST` | `/api/predict` | Severity prediction |

**`GET /api/dashboard`** — fields read by the UI:

```jsonc
{
  "kpis": {
    "total_drugs": 0,
    "total_reports": 0,
    "serious_reports": 0,
    "non_serious_reports": 0,
    "total_reactions": 0
  },
  "monthly_trend": [{ "month_label": "Jan 2025", "total_reports": 0 }],
  "top_reactions": [{ "name": "Headache", "reports": 0 }]
}
```

**Drug objects** (from `/api/drugs` and `/api/drugs/search`) may be a bare array or wrapped in `data` / `drugs`. Name, class and report count are read from the first available of:

- name: `name`, `drug_name`, `ingredient_name`
- category: `drug_class_name`, `drug_class`, `category`
- reports: `total_reports`, `reports_count`, `report_count`, `reports`

**`POST /api/predict`**

```jsonc
// request
{ "age_years": 55, "sex": "F", "drug_name": "Paracetamol", "reactions": ["Headache"] }

// response fields used by the UI
{ "severe_probability": 0.0, "risk_tier": "low", "predicted_severe": false }
```

## Known Limitations

Current state of the frontend, so nobody is surprised:

- **Backend required.** Every page loads its data from the API. If the backend is down or the URL in `api.js` is stale (free ngrok URLs change on every restart), pages show empty values or error messages.
- **Recent signals and risk distribution are empty.** `CurelyticsAPI.signals()` currently returns an empty list, so the Dashboard's signals table and risk-distribution chart have no data.
- **Drug Explorer shows no adverse effects.** `ingredientProfile()` returns an empty `effects` array and an empty description.
- **Analytics filters have no effect.** The period and ingredient filters trigger a reload, but `CurelyticsAPI.analytics()` does not accept or apply them.
- **Fixed prediction inputs.** `latestPrediction()` always sends age 55, sex `F` and reaction `Headache`; only the drug name changes.
- **Score scale.** The UI prints the model score as `<score>/100` and uses it as a percentage width. Confirm that `severe_probability` is returned on a 0–100 scale, not 0–1.
- **Leftover "demo" wording.** Some captions and error messages still say "Illustrative demo data" / "local demo data" even though data now comes from the API, and the navbar status badge stays on "Checking API…" because `health()` is never called.
- **Placeholder content.** The Team page still has placeholder names, roles and descriptions, and the images in `assets/images/team/` are empty files.

## Team

Five contributors. Member names, roles and links are still placeholders in `team.html` — add them there.

---

© 2026 Curelytics — Drug Safety Intelligence. Built for research and educational purposes.
