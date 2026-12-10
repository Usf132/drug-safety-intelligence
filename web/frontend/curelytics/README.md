# Curelytics

Curelytics is a static, frontend-only demonstration of a drug-safety analytics interface.

## Run locally

1. Extract the project folder.
2. Open the folder in Visual Studio Code.
3. Install/use the Live Server extension.
4. Right-click `index.html` and choose **Open with Live Server**.

No Python, FastAPI, PostgreSQL, Docker, API key, or backend setup is required.

## Demo data

`assets/js/api.js` contains the local JavaScript demo data layer. The existing page scripts call `CurelyticsAPI` just like an API client, but all methods return illustrative local data without making network requests.

The data is fictional/illustrative and exists only to demonstrate the interface. It is not sourced from real pharmacovigilance records, is not clinical evidence, and must not be used to make healthcare decisions. The AI Intelligence analysis scores are mock values, not output from a validated ML model.

## Main pages

- `index.html` — Dashboard
- `drug-explorer.html` — Drug Explorer
- `intelligence.html` — AI Intelligence demo
- `analytics.html` — Analytics
- `about.html` — About
- `team.html` — Our Team

## Project structure

- `assets/css/` — Stylesheets
- `assets/js/api.js` — Local mock API and demo dataset
- `assets/js/` — Page interactions and rendering
- `assets/images/` — Brand and team images

## Future integration

The UI keeps a single `CurelyticsAPI` interface so a real backend or Data Engineering pipeline can be connected later by replacing the implementation in `assets/js/api.js`, without rewriting each page's rendering logic.
