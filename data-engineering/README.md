# ⚙️ Data Engineering

### Data Pipeline Documentation

*From external drug-safety sources to validated Silver data, analytical Gold datasets, and an Azure SQL warehouse.*

**Drug-Safety Intelligence Platform · DEPI Graduation Project**

![Architecture](https://img.shields.io/badge/architecture-Medallion%20(Bronze%2FSilver%2FGold)-blue?style=flat-square)
![Sources](https://img.shields.io/badge/sources-RxNav%20%2B%20openFDA-informational?style=flat-square)
![Environment](https://img.shields.io/badge/environment-Google%20Colab%20%2B%20Azure-0078D4?style=flat-square)
![Formats](https://img.shields.io/badge/formats-JSONL%20%2F%20Parquet%20%2F%20CSV-success?style=flat-square)

[Directory Structure](#-directory-structure) · [Architecture](#-pipeline-architecture) · [Pipeline Stages](#-pipeline-stages) · [SQL](#-sql-assets) · [Dependencies](#-dependencies) · [Execution](#-execution-guide) · [Data Governance](#-data-quality--safety)

> [!IMPORTANT]
> **Execution note:** These notebooks are designed to run in **Google Colab** and interact with **Google Drive** and **Azure Data Lake Storage (ADLS)**. They do not form a single local command-line pipeline. Configure credentials, storage access, and write controls before running any notebook that writes data.

---

## 📚 Overview

This directory contains the project's data-engineering workflow: source extraction, Bronze staging, Bronze-to-Silver cleaning, Silver-to-Gold transformation, and SQL warehouse assets.

The pipeline combines drug terminology and safety information from **RxNav/RxNorm** and **openFDA**. It preserves source data, creates validated intermediate datasets, handles duplicate reports, and produces analytical tables for downstream exploration.

| Area | Description |
|:-----|:------------|
| **Source systems** | RxNav, openFDA Adverse Events, and openFDA Drug Labels |
| **Processing environment** | Google Colab notebooks with Google Drive and Azure storage access |
| **Storage layers** | Bronze, Silver, and Gold |
| **Intermediate format** | JSONL for extracted source files and Parquet for Silver datasets |
| **Analytical output** | Gold dimension tables, a drug-safety fact table, and drug–reaction analytical pairs |
| **Warehouse assets** | SQL schema, warehouse schema, and ETL stored procedures |

---

## 📁 Directory Structure

```text
data-engineering/
├── README.md
├── notebooks/
│   ├── 01_data_ingestion.ipynb       # RxNav/openFDA extraction and Bronze staging
│   ├── 02_data_cleaning.ipynb        # Bronze sources to validated Silver Parquet
│   ├── 03_data_transformation.py     # Pandas Silver-to-Gold transformation functions
│   └── 04_etl_pipeline.ipynb         # Colab Silver-to-Gold ETL and validation
└── sql/
    ├── database_schema.sql           # Initial relational schema (MySQL-style syntax)
    ├── stored_procedures.sql         # Azure SQL ETL logging and load procedures
    └── warehouse_schema.sql          # Azure SQL data-warehouse schema
```

---

## 🔄 Pipeline Architecture

The workflow follows a Medallion-style organization. Each layer has a distinct purpose and should be treated as a separate data-quality boundary.

```mermaid
flowchart TD
    A["RxNav / RxNorm"] --> B["01 · Data ingestion"]
    C["openFDA Adverse Events"] --> B
    D["openFDA Drug Labels"] --> B
    B --> E["Raw extraction files<br/>Google Drive · JSONL"]
    E --> F["Bronze<br/>Source-aligned staging"]
    F --> G["02 · Data cleaning<br/>Validation & quarantine"]
    G --> H["Silver<br/>Validated Parquet tables"]
    H --> I["03 · Transformation functions<br/>Pandas"]
    I --> J["04 · Gold ETL notebook<br/>Validation & export"]
    J --> K["Gold<br/>Dimensions · Facts · Analytics"]
    K --> L["SQL warehouse assets<br/>Azure SQL"]
```

### Layer responsibilities

| Layer | Purpose | Main representation |
|:------|:--------|:-------------------|
| **Raw / Bronze** | Retain extracted source data and stage source-aligned files before cleaning. | JSONL and source files in Drive / ADLS |
| **Silver** | Validate, normalize, and structure records while preserving source values and rejected-record traceability. | Parquet tables |
| **Gold** | Build analytical dimensions, fact records, and derived drug–reaction datasets. | CSV outputs |
| **Warehouse** | Define relational and analytical SQL structures and support ETL logging/loading operations. | Azure SQL objects and SQL scripts |

> [!NOTE]
> The architecture describes the repository's documented workflow. The ingestion notebook currently uploads `openfda_event` files to the ADLS Bronze layer; RxNav and drug-label data are staged separately. Do not assume every source follows the same upload path.

---

## 🧩 Pipeline Stages

### 1. Data Ingestion

**Notebook:** `notebooks/01_data_ingestion.ipynb`

Runs in Google Colab and extracts source data for the following eight ingredients:

- Acetaminophen
- Ibuprofen
- Omeprazole
- Amoxicillin
- Metformin
- Atorvastatin
- Lisinopril
- Sertraline

#### Data sources

| Source | Data collected | Role in the pipeline |
|:-------|:---------------|:---------------------|
| **RxNav / RxNorm** | RxCUI lookup, brand names, drug concepts, related concepts, and drug classes | Drug terminology and standardization reference |
| **openFDA Adverse Events** | Monthly JSONL files per ingredient, starting from 2023 | Reported adverse-event information |
| **openFDA Drug Labels** | Paginated label records per ingredient | Drug-label and safety-reference information |

#### Workflow

1. Mount Google Drive in the Colab runtime.
2. Configure the required API credentials and secrets.
3. Extract data from the external APIs.
4. Save JSONL files in Google Drive.
5. Generate a `manifest.json` containing file information.
6. Upload openFDA adverse-event files to Azure Data Lake Storage (**ADLS**).

The notebook supports resuming interrupted extraction by skipping existing non-empty local files.

#### Raw output layout

```text
raw/
├── rxnav/
├── openfda_event/
├── labels/
└── manifest.json
```

**Storage behavior:** The ADLS upload section currently uploads `openfda_event` files to the Bronze layer. RxNav and drug-label data are staged separately; verify their configured destinations before assuming they are present in Bronze.

---

### 2. Data Cleaning — Bronze → Silver

**Notebook:** `notebooks/02_data_cleaning.ipynb`

Processes three Bronze source groups and converts them into validated Silver Parquet tables.

#### Sources and Silver tables

| Source | Silver tables |
|:-------|:--------------|
| **openFDA Events** | `reports`, `drugs`, `reactions` |
| **RxNorm** | `responses`, `concepts`, `classes` |
| **FDA Drug Labels** | `labels`, `label_source`, `label_rxcui`, `label_identifiers`, `label_adverse_reactions` |

#### Additional outputs

- Data manifests
- Data dictionaries
- Data-quality reports
- Quarantined records
- Report lookup index

#### Data-quality rules

- **Bronze is immutable:** source-aligned Bronze data is not modified by the cleaning process.
- **Preserve raw values:** original values are retained alongside cleaned values where applicable.
- **Preserve identifiers:** identifiers remain strings to avoid losing formatting or precision.
- **No silent imputation:** missing values are not silently filled with assumed values.
- **Quarantine rejected data:** rejected records are stored with their rejection reasons for review.
- **Avoid causal claims:** drug–reaction co-occurrence is not interpreted as proof of causation.

#### Write protection

The notebook uses write controls and destination validation to protect ADLS data. Review these controls before execution:

- `WRITE`
- `APPROVED`
- `RUN_OPENFDA_BATCH`
- `OPENFDA_WRITE`

Set `WRITE = False` for a dry run. Review **all** write flags and destination settings before enabling actual writes. A dry run should be used to inspect planned operations before changing cloud storage.

---

### 3. Silver-to-Gold Transformation

**Files:** `notebooks/03_data_transformation.py` and `notebooks/04_etl_pipeline.ipynb`

The transformation module contains Pandas functions for report deduplication and construction of patient, case, drug, reaction, and fact tables.

The ETL notebook reads Silver Parquet data, applies the transformation functions, performs validation, and uploads the resulting CSV files to the Gold layer.

#### Gold output layout

```text
gold/
├── dimension_tables/
│   ├── dim_patient.csv
│   ├── dim_case.csv
│   ├── dim_drug.csv
│   └── dim_reaction.csv
├── fact_tables/
│   └── fact_drug_safety.csv
└── analytical_datasets/
    └── drug_reaction_pairs.csv
```

#### Gold data products

| Output | Purpose |
|:-------|:--------|
| `dim_patient.csv` | Patient-level dimension output produced by the transformation workflow. |
| `dim_case.csv` | Case-level dimension output. |
| `dim_drug.csv` | Drug dimension output. |
| `dim_reaction.csv` | Reaction dimension output. |
| `fact_drug_safety.csv` | Fact records representing reported drug–event relationships. |
| `drug_reaction_pairs.csv` | Analytical dataset of drug–reaction pairs for downstream exploration. |

> [!IMPORTANT]
> The fact table and analytical pairs represent relationships found in submitted reports. They do **not** establish that a drug caused a reaction. FAERS is a spontaneous reporting system, and its records have reporting limitations and potential biases.

---

## 🗄️ SQL Assets

The `sql/` directory contains scripts for different database contexts.

| File | Description | Database context |
|:-----|:------------|:-----------------|
| `database_schema.sql` | Initial relational database schema. | MySQL-style syntax |
| `warehouse_schema.sql` | Data-warehouse schema, including dimensions and fact tables. | Azure SQL |
| `stored_procedures.sql` | ETL logging and data-loading stored procedures. | Azure SQL |

> [!WARNING]
> These scripts do not all target the same SQL dialect or database context. Review the syntax, dependencies, object names, and execution order before running them. In particular, do not assume the MySQL-style initial schema can be executed unchanged in Azure SQL.

---

## 🧰 Dependencies

The notebooks use libraries and runtime modules including:

| Dependency | Main use |
|:-----------|:---------|
| **Python** | Pipeline orchestration and transformation logic |
| **Pandas** | Tabular cleaning and Silver-to-Gold transformations |
| **NumPy** | Numerical and data-processing operations |
| **PyArrow** | Parquet reading and writing |
| **Requests** | External API requests |
| **urllib3** | HTTP transport support |
| **Azure Identity** | Azure authentication |
| **Azure Storage SDKs** | ADLS access and file operations |
| **Google Colab modules** | Notebook runtime and Google Drive integration |

Dependencies are installed or checked within the relevant notebooks. Use each notebook's setup section as the source of truth for its exact package versions and runtime requirements.

---

## ▶️ Execution Guide

The notebooks are designed for **Google Colab + Azure** rather than a single local CLI invocation.

### Recommended execution order

| Order | File | Purpose |
|:-----:|:-----|:--------|
| 1 | `notebooks/01_data_ingestion.ipynb` | Extract source data and prepare raw staging files. |
| 2 | `notebooks/02_data_cleaning.ipynb` | Process Bronze sources and write validated Silver Parquet tables. |
| 3 | `notebooks/03_data_transformation.py` | Provide the Pandas transformation functions used by the Gold workflow. |
| 4 | `notebooks/04_etl_pipeline.ipynb` | Run Silver-to-Gold transformations, validation, and Gold export. |

### Before running

1. Open the notebooks in Google Colab.
2. Review each notebook's configuration and setup cells.
3. Configure the required API credentials through the intended Colab Secrets or credential mechanism.
4. Mount Google Drive where required.
5. Configure Azure authentication and verify access to the intended ADLS account and containers.
6. Confirm source paths, destination paths, and write-protection flags.
7. Run a dry run where supported before enabling writes.
8. Execute the notebooks in the recommended order and review generated manifests, quality reports, and validation outputs.

> [!CAUTION]
> Do not enable cloud writes until the destination account, container, folder, and batch scope have been checked. Avoid committing API keys, access tokens, connection strings, or other secrets to the repository.

---

## ✅ Data Quality & Safety

The pipeline is intended to make reported adverse-event data more consistent and usable for analysis. Its outputs remain subject to source-system limitations.

- Retain source data and manifests to support lineage and reproducibility.
- Preserve original values and identifiers where possible.
- Record validation failures and quarantine reasons rather than silently discarding rejected records.
- Document transformations and deduplication rules.
- Validate row counts, schemas, null behavior, and output files between stages.
- Keep storage writes controlled and destination-specific.
- Interpret drug–reaction relationships as reported co-occurrences, not causal findings.
- Do not use these datasets as a substitute for clinical assessment or professional pharmacovigilance review.

---

## 🔗 Related Project Documentation

- [**Project repository**](https://github.com/Usf132/drug-safety-intelligence)
- [**Data Engineering directory**](https://github.com/Usf132/drug-safety-intelligence/tree/main/data-engineering)
- [**Main project documentation**](https://github.com/Usf132/drug-safety-intelligence/blob/main/docs/README.md)

---

<div align="center">

<sub>Drug-Safety Intelligence Platform · DEPI Graduation Project · Public, anonymized data only · Pipeline descriptions reflect the documented repository workflow</sub>

</div>
