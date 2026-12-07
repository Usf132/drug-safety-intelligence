# Model Card: Adverse-Event Report Severity Model

**Project:** Drug Safety Intelligence Platform
**Model:** HistGradientBoosting classifier (tuned), wrapped in a scikit-learn `Pipeline` (preprocessing + model in one file)
**Files:** `model/severity_model.joblib`, `model/severity_model_info.json`
**Served by:** `app.py` (FastAPI): `POST /predict`, `POST /predict/batch`

---

## 1. What the model does

Given a single adverse-event report (FAERS, via openFDA), the model estimates **how likely the report is to describe a severe outcome**, defined as **death or hospitalization**.

> **Target:** `severe = 1` if `death` is true **or** the outcome code is `DE` (death) or `HO` (hospitalization); otherwise `0`.
> About **33%** of the reports in the data are severe, so this is a moderately imbalanced binary classification problem.

Its purpose is **triage**: ranking and flagging incoming reports so that analysts can look at the most likely severe ones first. It does **not** diagnose, and it does **not** say that a drug caused harm.

## 2. Training data

- **Source:** the gold layer of the platform's data warehouse (star schema): `dim_case`, `dim_patient`, `dim_drug`, `fact_drug_safety` (ADLS filesystem `drugsafetyplatform`).
- **Size:** about 330,000 reports (one row per report after joining the tables).
- **Split:** chronological by report receive date: **64% train / 16% validation / 20% test**. The test set is the most recent data, so the evaluation mimics real use (train on the past, predict the future).
- **Final model:** same recipe refit on train + validation; evaluated once on the untouched test set.

## 3. Input (what the model needs)

All fields are optional. Missing values are handled (numeric: median imputation + missing indicator; categorical: `"unknown"`).

| Field | Type | Example | Notes |
| --- | --- | --- | --- |
| `age_years` | number | `70` | Valid range 0-110, otherwise treated as missing |
| `weight_kg` | number | `65` | Valid range 1-300, otherwise treated as missing |
| `sex` | string | `"F"` | `M`, `F`, or unknown |
| `occp_cod` | string/number | `5` | Reporter occupation code |
| `reporter_country` | string | `"US"` | Country of the reporter |
| `occr_country` | string | `"GB"` | Country where the event occurred |
| `drug_name` | string | `"DUPILUMAB"` | Upper-cased automatically |
| `drug_class_name` | string | `"Interleukin-4 Receptor alpha Antagonist [EPC]"` | Established pharmacologic class |
| `reactions` | list of strings | `["Sepsis","Pneumonia"]` | MedDRA reaction terms, case-insensitive |
| `n_reactions` | integer | `2` | Optional; defaults to the number of reactions sent |
| `receive_date` | date | `"2026-03-01"` | Only the **month** is used |

### Features the API builds internally (the backend does not need to send them)

- `age_group`: baby (0-2\], child (2-12\], teen (12-18\], adult (18-40\], mid (40-65\], senior (65-110\]
- `same_country`: 1 if reporter country equals event country
- `month`: from `receive_date`
- **150 binary reaction flags** (`rx_<term>`): 1 if that reaction appears in the report. These are the 150 most frequent reaction terms in the *training* reports, after removing outcome-revealing terms.

### Leakage control

Reaction terms that directly reveal the outcome (e.g. *Death*, *Hospitalisation*, *Completed suicide*, *Cardiac arrest*) were **excluded** from the features, and the reaction list was chosen **from training reports only**. Sending these terms to the API has no effect.

## 4. Output

```json
{
  "severe_probability": 0.67,
  "predicted_severe": true,
  "risk_tier": "high",
  "threshold": 0.4,
  "unseen_values": {}
}
```

*(values are illustrative)*

| Field | Meaning |
| --- | --- |
| `severe_probability` | Model score between 0 and 1 (see the calibration note below) |
| `predicted_severe` | `true` if the score is >= `threshold` (default **0.4**, stored in `severity_model_info.json`) |
| `risk_tier` | `low` (< 0.4), `medium` (0.4 to < 0.7), `high` (>= 0.7) |
| `threshold` | The decision threshold used |
| `unseen_values` | Drug names / countries / classes the model never saw in training (the prediction still works, but is less reliable) |

### Calibration note

The model was trained with `class_weight="balanced"`, which makes the score **higher than the true probability**. Treat it as a **risk score for ranking**, not as a literal percentage. The tiers are more interpretable: on the held-out test set the actual share of severe reports was roughly:

| Tier | Share of reports | Actual severe rate |
| --- | --- | --- |
| low | ~47% | ~10% |
| medium | ~31% | ~39% |
| high | ~21% | ~71% |

## 5. What to expect from it

**Performance (held-out test set, latest 20% of reports)**

- ROC-AUC about **0.83**, PR-AUC about **0.71** (baseline severe rate is about 33%).
- The exact numbers for the shipped model at the chosen threshold are saved in `severity_model_info.json` -> `test_metrics`, and returned by `GET /model-info`.
- Threshold trade-off: a **lower** threshold catches more severe reports (higher recall) but flags more reports that are not severe (lower precision). At 0.3 about 9 in 10 severe reports are caught with roughly half of the flagged ones being truly severe; at 0.5 recall drops to about 3 in 4 while precision rises to about 0.57-0.6. The threshold can be changed without retraining.

**Typical behavior**

- Reports with serious-illness reactions (e.g. *Sepsis*, *Pneumonia*, *Dehydration*, *Acute kidney injury*, *Toxicity to various agents*), many reactions, or older patients tend to score higher.
- Reports with mild, common reactions (e.g. headache, rash) and no serious signals tend to score lower.
- The most influential features are certain drug names/classes, serious-illness reaction flags, reporter country and reporter occupation.

## 6. Limitations and responsible use

- **Not a clinical tool.** Do not use it to make decisions about an individual patient's treatment.
- **Association, not causation.** The model learns patterns in reporting. A drug name with a high or low score reflects *who reports and why* (for example, patient-support programs produce many mild reports), not how dangerous the drug is.
- **FAERS biases:** voluntary reporting, under-reporting, duplicates, missing fields, and no exposure denominators.
- **Time drift:** reporting patterns change. The model should be re-evaluated and retrained periodically on newer data.
- **New or rare drugs/countries:** unseen categories are ignored by the encoder, so predictions for them rely mostly on reactions, age and other fields. Check `unseen_values`.
- **Only 150 reaction terms** are used; other reactions are ignored.
- **Environment:** `scikit-learn` must be the same version used for training (stored in `severity_model_info.json`); otherwise loading may fail or give wrong results.

## 7. Intended use

| Appropriate | Not appropriate |
| --- | --- |
| Prioritizing reports for pharmacovigilance / analyst review | Individual medical or treatment decisions |
| Dashboards and monitoring of risk-tier trends | Concluding that a drug is safe or unsafe |
| Feeding risk tiers to other platform components | Legal or regulatory decisions without expert review |
