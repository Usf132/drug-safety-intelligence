<div align="center">

# 💊 Drug-Safety Intelligence Platform

### Project Documentation

*From raw FDA adverse-event reports to clean, standardized, analysis-ready drug-safety data.*

**Digital Egypt Pioneers Initiative (DEPI) · Graduation Project**

![Phase](https://img.shields.io/badge/phase-planning%20%26%20requirements-orange?style=flat-square)
![Data](https://img.shields.io/badge/data-FAERS%20%2B%20RxNorm-blue?style=flat-square)
![Timeline](https://img.shields.io/badge/timeline-24%20Oct%20→%201%20Dec%202026-green?style=flat-square)
![Docs](https://img.shields.io/badge/docs-PDF-informational?style=flat-square)

[Contents](#-contents) · [Overview](#-overview) · [Pipeline](#-pipeline) · [Requirements](#-scope--requirements) · [Targets](#-key-targets) · [Timeline](#timeline) · [Team](#team)

</div>

> [!IMPORTANT]
> **Safety disclaimer:** This platform analyzes *reported adverse events* and identifies statistical reporting patterns. A detected signal is not proof that a drug caused an event. The platform does not provide medical advice, diagnosis, treatment recommendations, or replace qualified pharmacovigilance review.

---

## 📚 Contents

| Document | Description |
|:---------|:------------|
| [**Project Documentation (PDF)**](final_documentation.pdf) | Project planning, literature review, requirements, and references in one document |

### What's inside

| # | Section | Covers |
|:-:|:--------|:-------|
| 1 | **Project Planning & Management** | Overview, problem statement, objectives, scope, timeline, milestones, team roles, risks, and success metrics |
| 2 | **Literature Review** | FAERS and RxNorm, related systems (openFDA, OpenVigil, AEOLUS, VigiBase), comparison, and research gap |
| 3 | **Requirements Gathering** | Stakeholders, functional and non-functional requirements, data and technical requirements, constraints, and acceptance criteria |

---

## 🎯 Overview

The Drug-Safety Intelligence Platform is designed to transform publicly available FDA Adverse Event Reporting System (**FAERS**) data into a clean, standardized, analysis-ready dataset. It uses **RxNorm** to normalize drug identifiers and names, applies data-quality and duplicate-handling steps, and makes adverse-event reporting patterns accessible through an interactive dashboard.

The project focuses on the data-engineering workflow behind drug-safety analysis: acquiring raw reports, validating and transforming records, standardizing drug references, preparing analytical data, and presenting statistical signals for further investigation.

An AI component may be explored as an additional layer. Its final features and evaluation criteria remain subject to scope definition.

| Area | Description |
|:-----|:------------|
| **Primary goal** | Build an end-to-end pipeline that converts raw FAERS reports into a clean, standardized dataset and exposes the resulting information through a searchable dashboard. |
| **Data sources** | FDA FAERS adverse-event reporting data and RxNorm terminology resources. |
| **Planned stack** | Python · SQL · PostgreSQL · dbt · OHDSI Usagi · Parquet · Docker |
| **Planned AI exploration** | Potential support for drug-name matching and data exploration. The final AI use case is not yet fixed. |
| **Primary output** | Analysis-ready drug and adverse-event data, statistical reporting signals, and dashboard visualizations. |

### Project objectives

- **Data ingestion:** Collect and organize public FAERS data and the terminology resources needed for drug standardization.
- **Data quality:** Clean, validate, and transform raw records into a consistent analytical structure.
- **Duplicate handling:** Identify and handle duplicate reports using documented rules.
- **Drug standardization:** Map reported drug names to standardized RxNorm concepts where possible, while retaining traceability for unmatched records.
- **Signal analysis:** Calculate selected disproportionality measures, including Proportional Reporting Ratio (**PRR**) and Reporting Odds Ratio (**ROR**).
- **Data exploration:** Present searchable results and reporting patterns through an interactive dashboard.
- **Responsible interpretation:** Communicate limitations clearly and avoid presenting statistical associations as established causation.

---

## 🔄 Data Pipeline

The workflow below represents the intended end-to-end architecture. Individual implementation details and tools may evolve during development.

```mermaid
flowchart LR
    A["📥 Data ingestion<br/>FAERS + RxNorm"] --> B["🧹 Data cleaning<br/>Validation & normalization"]
    B --> C["🔁 Duplicate handling<br/>Identify & resolve duplicates"]
    C --> D["💊 Drug standardization<br/>RxNorm mapping"]
    D --> E["🗄️ Analytical data model<br/>Structured, analysis-ready data"]
    E --> F["📊 Signal analysis<br/>PRR / ROR"]
    F --> G["🖥️ Interactive dashboard<br/>Search & visualization"]
```

### Pipeline stages

| Stage | Main responsibility | Expected output |
|:------|:--------------------|:----------------|
| **1. Ingestion** | Acquire FAERS reports and RxNorm reference data. | Raw source data |
| **2. Cleaning & validation** | Check required fields, formats, invalid values, and data consistency. | Validated records |
| **3. Deduplication** | Detect duplicate reports according to defined business rules. | Deduplicated records |
| **4. RxNorm mapping** | Standardize reported drug names and preserve mapping status. | Standardized drug references |
| **5. Analytical modeling** | Organize processed data into structures suitable for querying and analysis. | Analysis-ready dataset |
| **6. Signal analysis** | Calculate PRR and ROR for selected drug–event reporting combinations. | Statistical signal results |
| **7. Dashboard** | Support search, filtering, and visualization of reporting patterns. | Interactive data-exploration interface |

### Statistical analysis

The planned signal-analysis layer includes two commonly used disproportionality measures:

- **PRR (Proportional Reporting Ratio):** Compares the proportion of a selected adverse event among reports for a particular drug with the corresponding proportion among reports for other drugs.
- **ROR (Reporting Odds Ratio):** Compares the odds of reporting a selected event for a particular drug with the reporting odds for other drugs.

These measures identify disproportionate reporting patterns. They are screening tools, not measures of incidence or proof of causality. Results require careful interpretation and, where appropriate, expert review.

---

## 🧭 Scope & Requirements

### In scope

- Public FAERS data ingestion and processing.
- Data cleaning, validation, and duplicate handling.
- Drug-name standardization using RxNorm.
- Analytical data modeling and structured storage.
- PRR and ROR calculations for exploratory signal detection.
- Searchable dashboard and reporting-pattern visualizations.
- Data-quality checks, testing, and technical documentation.
- Exploration of a clearly scoped AI-supported feature, subject to team agreement.

### Out of scope

- Medical diagnosis or clinical decision-making.
- Medication or treatment recommendations.
- Establishing causal relationships between drugs and adverse events.
- Clinical risk prediction or patient-specific risk scoring.
- Drug–drug interaction checking.
- Replacing medical professionals or formal pharmacovigilance systems.

### Key stakeholders

| Stakeholder | Interest |
|:------------|:---------|
| **Researchers** | Explore reported drug–event patterns and identify topics for further investigation. |
| **Pharmacists & pharmacovigilance professionals** | Review statistical reporting signals as an exploratory source of information. |
| **Data analysts** | Search, filter, and examine standardized adverse-event data. |
| **Project evaluators** | Assess the system's technical implementation, data quality, usability, and documentation. |

### Core requirements

| Category | Requirement |
|:---------|:------------|
| **Functional** | Ingest and process FAERS data. |
| **Functional** | Clean and validate source records. |
| **Functional** | Detect and handle duplicate reports. |
| **Functional** | Map drug names to RxNorm concepts and identify unmatched records. |
| **Functional** | Calculate selected PRR and ROR statistics. |
| **Functional** | Allow users to search and explore processed data through a dashboard. |
| **Non-functional** | Provide reliable and reproducible data-processing steps. |
| **Non-functional** | Maintain traceability from processed records to their source data where feasible. |
| **Non-functional** | Support responsive search and dashboard interactions. |
| **Non-functional** | Document data limitations and communicate statistical results responsibly. |

---

## 📈 Key Targets

The following are **project targets**, not verified achievements. Final measurements should be reported after testing against a documented dataset and evaluation procedure.

| Metric | Target | How it should be evaluated |
|:-------|:------:|:---------------------------|
| RxNorm mapping rate | **≥ 90%** | Successfully mapped eligible drug records divided by all eligible records, using a documented matching policy. |
| Duplicate removal | **≥ 95%** | Duplicate records correctly identified and handled against a reviewed duplicate reference set. |
| Search response time | **< 3 s** | Measured response time for representative dashboard queries under a defined test environment. |
| Signal detection accuracy | **≥ 80%** | Evaluated against a documented reference set and an explicitly defined meaning of accuracy. |
| Test pass rate | **≥ 90%** | Passed test cases divided by all executed test cases. |

> [!NOTE]
> The signal-detection target needs a clear evaluation protocol and reference labels before it can be interpreted as a meaningful accuracy measure. PRR/ROR thresholds alone do not establish clinical validity.

---

<a id="timeline"></a>

## 🗓️ Timeline

**24 October – 1 December 2026**

The schedule below is the original project plan and milestone baseline.

```mermaid
gantt
    title Project Timeline (2026)
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    section Foundation
    Planning            :a1, 2026-10-24, 4d
    Literature review   :a2, 2026-10-26, 8d
    Requirements        :a3, 2026-10-30, 7d
    section Build
    Data collection     :b1, 2026-10-31, 13d
    System design       :b2, 2026-11-03, 8d
    Development         :b3, 2026-11-10, 14d
    section Delivery
    Testing             :c1, 2026-11-22, 6d
    Documentation       :c2, 2026-11-24, 8d
```

| Milestone | Date | Deliverable |
|:----------|:----:|:------------|
| **M1** Project kickoff | 27 Oct | Approved scope and plan |
| **M2** Literature review | 2 Nov | Review section and references |
| **M3** Requirements approved | 5 Nov | Requirements specification |
| **M4** Design approved | 10 Nov | Architecture and UI mockups |
| **M5** Clean dataset ready | 12 Nov | FAERS data cleaned and mapped to RxNorm |
| **M6** First prototype | 17 Nov | Working prototype with search and signal exploration |
| **M7** Testing complete | 27 Nov | Test report and fixes |
| **M8** Final documentation | 1 Dec | Final PDF uploaded to GitHub |

---

## 👥 Team

| | Member | Role | Documentation ownership |
|:-:|:-------|:-----|:------------------------|
| <img src="https://github.com/Usf132.png" width="48" alt="Youssef Saad"> | [**Youssef Saad**](https://github.com/Usf132) | **Team Leader** | **§2.1–2.3** Literature review: introduction, data sources, and similar systems |
| <img src="https://github.com/ran-da25.png" width="48" alt="Randa Gomaa"> | [**Randa Gomaa**](https://github.com/ran-da25) | Team Member | **§1.1–1.4** Overview, problem statement, objectives, and scope |
| <img src="https://github.com/MariamAbdelaziz21.png" width="48" alt="Mariam Abdelaziz"> | [**Mariam Abdelaziz**](https://github.com/MariamAbdelaziz21) | Team Member | **§1.5–1.9** Timeline, milestones, team roles, risks, and success metrics |
| <img src="https://github.com/ohanna725.png" width="48" alt="Olivia Hanna"> | [**Olivia Hanna**](https://github.com/ohanna725) | Team Member | **§2.4, 2.5, 3.1** Comparison, research gap, and stakeholders |
| <img src="https://github.com/Abanob-Ayman.png" width="48" alt="Abanoub Ayman"> | [**Abanoub Ayman**](https://github.com/Abanob-Ayman) | Team Member | **§3.2–3.7** Functional and non-functional requirements, data and technical requirements, constraints, and acceptance criteria |

### Shared responsibilities

All team members contribute to **data engineering**, **quality assurance**, and **documentation**.

Detailed technical assignments across data engineering, backend, frontend, and testing are to be agreed by the team and documented once finalized. This document does not assign unconfirmed implementation ownership.

---

## 📖 References & Data Responsibility

- **FDA FAERS:** Public adverse-event reporting data used as the primary source for reported drug-safety cases.
- **RxNorm:** Standardized drug terminology used to support drug-name and concept mapping.
- **Related systems reviewed:** openFDA, OpenVigil, AEOLUS, and VigiBase.

Only public, anonymized data is intended for this project. Source terms, reporting limitations, data-processing decisions, and mapping outcomes should be documented to support reproducibility and responsible interpretation.

---

<div align="center">

<sub>Public, anonymized data only · Items marked <i>planned</i> describe intended design, not confirmed completed work · Statistical reporting signals do not establish causation</sub>

</div>
