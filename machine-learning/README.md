<div align="center">

# 🖥 Adverse-Event Report Severity Model

### Model Card & Inference Documentation

*An exploratory machine-learning component for prioritizing FDA adverse-event reports for analyst review.*

**Drug Safety Intelligence Platform · Machine Learning**

![Model](https://img.shields.io/badge/model-HistGradientBoosting-blue?style=flat-square)
![Task](https://img.shields.io/badge/task-binary%20classification-purple?style=flat-square)
![Serving](https://img.shields.io/badge/API-FastAPI-green?style=flat-square)
![Use](https://img.shields.io/badge/use-analyst%20triage-orange?style=flat-square)

[Overview](#-overview) · [Data](#-training-data) · [Features](#-input-features) · [Inference](#-inference--api) · [Evaluation](#-evaluation) · [Limitations](#-limitations--responsible-use)

</div>

> [!IMPORTANT]
> **Safety disclaimer:** This model estimates patterns associated with a reported outcome in FAERS data. It does not establish that a drug caused an event, predict an individual patient's clinical outcome, provide medical advice, or replace professional pharmacovigilance review. Its output is an exploratory prioritization aid only.

---

## 📌 Model at a glance

| Item | Description |
|:-----|:------------|
| **Project** | Drug Safety Intelligence Platform |
| **Model** | Tuned `HistGradientBoostingClassifier`, wrapped in a scikit-learn `Pipeline` |
| **Task** | Binary classification of adverse-event reports |
| **Target** | Severe reported outcome: death or hospitalization |
| **Training source** | Platform Gold-layer warehouse tables |
| **Model artifact** | `model/severity_model.joblib` |
| **Model metadata** | `model/severity_model_info.json` |
| **Serving layer** | FastAPI (`app.py`) |
| **API endpoints** | `POST /predict`, `POST /predict/batch` |
| **Metrics endpoint** | `GET /model-info` |
| **Primary intended use** | Rank reports for further analyst review |

---

## 🎯 Overview

The Adverse-Event Report Severity Model receives a single FAERS adverse-event report and estimates how strongly its available attributes resemble reports associated with a **severe reported outcome**, defined in this project as death or hospitalization.

The model is intended for **triage and prioritization**. It can help analysts rank incoming reports so that higher-scoring records can be reviewed earlier. It does not diagnose, make patient-level clinical predictions, determine drug safety, or infer causality.

### Target definition

The binary target is constructed as follows:

```python
severe = 1 if death is True or outcome_code in {"DE", "HO"} else 0
```

- `DE`: death.
- `HO`: hospitalization.
- `severe = 0`: neither condition is recorded by the target rule.

Approximately **33%** of the reports in the training dataset are labeled severe. This makes the task a moderately imbalanced binary-classification problem.

---

## 🗄️ Training Data

| Attribute | Description |
|:----------|:------------|
| **Source** | Gold layer of the platform data warehouse |
| **Warehouse model** | Star schema |
| **Tables joined** | `dim_case`, `dim_patient`, `dim_drug`, `fact_drug_safety` |
| **Storage** | Azure Data Lake Storage (ADLS), filesystem `drugsafetyplatform` |
| **Dataset size** | Approximately 330,000 reports after joining the warehouse tables |
| **Record granularity** | One row per report in the model-training dataset |
| **Severe-label prevalence** | Approximately 33% |

### Chronological data split

The data is split by report receive date rather than randomly. The most recent records are held out for testing to better approximate the intended temporal use case: learning from historical reports and evaluating on later reports.

<box>

| Partition | Share | Purpose |
|:----------|:-----:|:--------|
| Training | **64%** | Fit preprocessing and model parameters |
| Validation | **16%** | Model selection and tuning |
| Test | **20%** | Final evaluation on the most recent, untouched records |

</box>

After model selection, the final training recipe is refit on the combined training and validation partitions. The resulting model is evaluated once on the untouched test partition.

> [!NOTE]
> The split is chronological by report receive date. The reported metrics should therefore be interpreted in the context of this dataset, period, target definition, and preprocessing pipeline; they are not guarantees of performance on future or external data.

---

## 🧩 Input Features

All input fields are optional. The preprocessing pipeline handles missing values: numeric features use median imputation with missing-value indicators, while categorical values use an `unknown` category.

### API input fields

| Field | Type | Example | Validation / notes |
|:------|:-----|:--------|:------------------|
| `age_years` | Number | `70` | Valid range 0–110; otherwise treated as missing |
| `weight_kg` | Number | `65` | Valid range 1–300; otherwise treated as missing |
| `sex` | String | `"F"` | `M`, `F`, or unknown |
| `occp_cod` | String / number | `5` | Reporter occupation code |
| `reporter_country` | String | `"US"` | Country of the reporter |
| `occr_country` | String | `"GB"` | Country where the event occurred |
| `drug_name` | String | `"DUPILUMAB"` | Normalized to uppercase automatically |
| `drug_class_name` | String | `"Interleukin-4 Receptor alpha Antagonist [EPC]"` | Established pharmacologic class |
| `reactions` | List of strings | `["Sepsis", "Pneumonia"]` | MedDRA reaction terms; matching is case-insensitive |
| `n_reactions` | Integer | `2` | Optional; defaults to the number of supplied reactions |
| `receive_date` | Date | `"2026-03-01"` | Only the month is used by the model |

### Engineered features

The API constructs the following features internally; the caller does not need to provide them separately:

- **`age_group`:** baby (0–2], child (2–12], teen (12–18], adult (18–40], mid (40–65], senior (65–110].
- **`same_country`:** `1` when reporter country equals event country.
- **`month`:** extracted from `receive_date`.
- **150 reaction indicators:** binary `rx_<term>` features for the 150 most frequent reaction terms in the training reports, after excluding outcome-revealing terms.

### Leakage control

Reaction terms that directly reveal or strongly encode the target outcome were excluded from the model features. Examples include *Death*, *Hospitalisation*, *Completed suicide*, and *Cardiac arrest*.

The 150 reaction terms were selected using training reports only. Outcome-revealing terms are excluded from the feature list, so including them in a request does not provide evidence to the model through these reaction flags.

This is an explicit control against target leakage: information that directly gives away the label must not be used as a predictive input.

---

## 🔌 Inference & API

The fitted preprocessing steps and classifier are packaged together in a single scikit-learn `Pipeline`, stored in `model/severity_model.joblib`. The FastAPI application loads this artifact and exposes single-record and batch prediction endpoints.

### Endpoints

| Method | Endpoint | Purpose |
|:------:|:---------|:--------|
| `POST` | `/predict` | Score one adverse-event report |
| `POST` | `/predict/batch` | Score multiple reports in one request |
| `GET` | `/model-info` | Return model metadata and saved test metrics |

### Example response

The following values are illustrative and do not represent a real report:

```json
{
  "severe_probability": 0.67,
  "predicted_severe": true,
  "risk_tier": "high",
  "threshold": 0.4,
  "unseen_values": {}
}
```

### Response fields

| Field | Meaning |
|:------|:--------|
| `severe_probability` | Model score between 0 and 1. Because of class weighting, do not interpret it as a calibrated clinical probability. |
| `predicted_severe` | Boolean decision: `true` when the score is greater than or equal to the configured threshold. |
| `risk_tier` | Score band: `low` below 0.4, `medium` from 0.4 to below 0.7, or `high` at or above 0.7. |
| `threshold` | Decision threshold used for the Boolean prediction; default is **0.4** and is stored in `severity_model_info.json`. |
| `unseen_values` | Drug names, countries, or drug classes not observed during training. Inference can continue, but reliability may be lower for these values. |

### Risk-tier interpretation

The following approximate proportions were observed on the held-out test data:

| Risk tier | Share of reports | Actual severe rate |
|:----------|:----------------:|:------------------:|
| **Low** | ~47% | ~10% |
| **Medium** | ~31% | ~39% |
| **High** | ~21% | ~71% |

The proportions are approximate and may not sum to exactly 100% because of rounding. The severe rate is an observed frequency within each test-set score tier, not a guarantee for an individual report.

### Score calibration and class weighting

The model was trained using `class_weight="balanced"`. This changes the effective class weighting during training and can make its raw output scores differ from real-world event probabilities. Accordingly:

- Treat `severe_probability` as a **model score for ranking**, not a literal percentage chance of death or hospitalization.
- Interpret risk tiers as coarse prioritization groups based on observed test-set behavior.
- Do not describe the score as calibrated unless a separate calibration procedure and evaluation support that claim.

---

## 📊 Evaluation

### Held-out test performance

The reported evaluation is on the most recent 20% of reports, held out by receive date.

| Metric | Approximate result | Interpretation |
|:-------|:------------------:|:---------------|
| **ROC-AUC** | **0.83** | Ability to rank severe reports above non-severe reports across thresholds |
| **PR-AUC** | **0.71** | Precision–recall performance; especially relevant for an imbalanced target |
| **Baseline severe rate** | **~33%** | Share of positive labels in the dataset |

The exact metrics for the shipped artifact are stored in `severity_model_info.json` under `test_metrics` and are returned by `GET /model-info`.

### Threshold trade-off

The decision threshold can be changed without retraining the model. A lower threshold generally increases recall while reducing precision; a higher threshold generally reduces the number of flagged reports while increasing precision.

| Threshold | Approximate behavior |
|:---------:|:--------------------|
| **0.3** | Catches about 9 in 10 severe reports; roughly half of flagged reports are truly severe. |
| **0.4** | Default threshold stored in model metadata. |
| **0.5** | Recall falls to about 3 in 4; precision rises to approximately 0.57–0.60. |

These values are approximate operating-point observations. Use the exact saved evaluation metrics for the shipped artifact when reporting performance.

### Typical model behavior

The following patterns were observed in model behavior and feature influence; they should not be interpreted as causal relationships:

- Reports containing serious-illness reaction terms, such as *Sepsis*, *Pneumonia*, *Dehydration*, *Acute kidney injury*, or *Toxicity to various agents*, tend to receive higher scores.
- Reports with mild, common reactions, such as headache or rash, and no other strong model signals tend to receive lower scores.
- Influential features include selected drug names and classes, serious-illness reaction flags, reporter country, and reporter occupation.

---

## ⚠️ Limitations & Responsible Use

### Data limitations

- **Voluntary reporting:** FAERS reports are not a representative sample of all drug use or all adverse events.
- **Under-reporting and reporting bias:** not every event is reported, and reporting practices differ across products, countries, reporters, and time periods.
- **Duplicates:** duplicate or follow-up reports may remain or be handled imperfectly despite warehouse processing.
- **Missing data:** report fields can be incomplete, inconsistently recorded, or unavailable.
- **No exposure denominator:** FAERS counts do not establish event incidence or the probability of harm among all exposed patients.

### Model limitations

- **Association, not causation:** scores reflect patterns in submitted reports, including who reports and why. A high or low score for a drug does not establish that the drug is dangerous or safe.
- **Temporal drift:** reporting patterns and data characteristics change. Performance should be re-evaluated periodically on newer time-based test data.
- **Unseen categories:** new or rare drugs, countries, and classes may be unknown to the encoder. Check `unseen_values`; predictions for these records may rely more heavily on other available features.
- **Limited reaction vocabulary:** only the 150 selected reaction terms are represented as binary reaction features. Other reaction terms do not contribute through these flags.
- **Environment compatibility:** use the scikit-learn version recorded in `severity_model_info.json`. Loading a serialized estimator with an incompatible version may fail or produce unreliable behavior.
- **No patient-level clinical validation:** the model has not been established as a clinical prediction tool and must not be used as one.

### Responsible-use rules

1. Use predictions only to help prioritize records for qualified analyst review.
2. Keep human review in the workflow; do not automate clinical, legal, or regulatory decisions from model scores.
3. Do not interpret the score as an individual patient's probability of death, hospitalization, or drug-related harm.
4. Do not infer that a drug caused an event or is safe based on report counts, risk tiers, or model outputs.
5. Monitor performance over time and re-evaluate before deploying the model on materially different data.
6. Document the model artifact version, metadata, threshold, data period, and evaluation results used for each deployment.

---

## ✅ Intended Use

| Appropriate use | Not appropriate use |
|:----------------|:--------------------|
| Prioritizing reports for pharmacovigilance and analyst review | Individual diagnosis, treatment, or patient-care decisions |
| Dashboard visualization and monitoring of report risk-tier trends | Declaring a drug safe or unsafe |
| Supporting exploratory review workflows elsewhere in the platform | Establishing drug–event causation |
| Comparing report-level model scores under a documented evaluation setup | Legal or regulatory decisions without qualified expert review |

---

## 📦 Model Artifacts & Reproducibility

| Artifact | Purpose |
|:---------|:--------|
| `model/severity_model.joblib` | Serialized scikit-learn preprocessing and classifier pipeline |
| `model/severity_model_info.json` | Model metadata, training/evaluation information, scikit-learn version, threshold, and `test_metrics` |
| `app.py` | FastAPI inference application |

For reproducible inference, keep the model artifact and its metadata together, use the recorded scikit-learn version, and verify that the configured threshold matches the intended deployment setting.

---

<div align="center">

<sub>Drug Safety Intelligence Platform · Exploratory report-prioritization model · FAERS reporting patterns do not establish causation or clinical risk</sub>

</div>
