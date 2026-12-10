# Data Engineering

This directory contains the project's ingestion, Bronze-to-Silver cleaning, Silver-to-Gold transformation, and SQL warehouse scripts. The notebooks run in Google Colab against Azure storage; they are not a single local command-line pipeline.

## Directory Structure

```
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

## Pipeline

### 1. Data Ingestion

**Notebook:** `notebooks/01_data_ingestion.ipynb`

Runs in Google Colab. Extracts data for eight ingredients:

- Acetaminophen
- Ibuprofen
- Omeprazole
- Amoxicillin
- Metformin
- Atorvastatin
- Lisinopril
- Sertraline

**Data sources:**

- **RxNav:** RxCUI lookup, brand names, drugs, related concepts, and drug classes.
- **openFDA Adverse Events:** Monthly JSONL files per ingredient, starting from 2023.
- **openFDA Drug Labels:** Paginated label records per ingredient.

**Workflow:**

1. Mount Google Drive.
2. Configure the required API credentials.
3. Extract data from the external APIs.
4. Save JSONL files in Google Drive.
5. Generate a `manifest.json` containing file information.
6. Upload openFDA adverse-event files to Azure Data Lake Storage (ADLS).

The notebook supports resuming interrupted extraction by skipping existing non-empty local files.

**Output:**

```
raw/
├── rxnav/
├── openfda_event/
├── labels/
└── manifest.json
```

The ADLS upload section currently uploads `openfda_event` files to the Bronze layer. RxNav and drug-label data are staged separately.

### 2. Data Cleaning (Bronze → Silver)

**Notebook:** `notebooks/02_data_cleaning.ipynb`

Processes three Bronze sources and converts them into validated Silver Parquet tables.

**Sources and Silver tables:**

| Source | Tables |
|---|---|
| openFDA Events | `reports`, `drugs`, `reactions` |
| RxNorm | `responses`, `concepts`, `classes` |
| FDA Drug Labels | `labels`, `label_source`, `label_rxcui`, `label_identifiers`, `label_adverse_reactions` |

**Additional outputs:**

- Data manifests
- Data dictionaries
- Data quality reports
- Quarantined records
- Report lookup index

**Data quality rules:**

- Bronze data is never modified.
- Raw values are preserved alongside cleaned values.
- Identifiers remain strings.
- Missing values are not silently imputed.
- Rejected records are stored in quarantine with rejection reasons.
- Drug-reaction co-occurrence is not treated as causal evidence.

**Write protection:**

The notebook uses write controls and destination validation to protect ADLS data. Before execution, review:

- `WRITE`
- `APPROVED`
- `RUN_OPENFDA_BATCH`
- `OPENFDA_WRITE`

Set `WRITE = False` for a dry run. Review all write flags and destination settings before enabling actual writes.

### 3. Silver-to-Gold Transformation

**Files:** `notebooks/03_data_transformation.py`, `notebooks/04_etl_pipeline.ipynb`

The transformation module contains Pandas functions for report deduplication and the construction of patient, case, drug, reaction, and fact tables.

The ETL notebook reads Silver Parquet data, applies transformations, performs validation, and uploads the resulting CSV files to the Gold layer.

**Gold outputs:**

```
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

The fact table represents report-level drug-event relationships based on reported data, not proven causation.

## SQL Scripts

| File | Description |
|---|---|
| `database_schema.sql` | Initial relational database schema using MySQL-style syntax. |
| `warehouse_schema.sql` | Azure SQL data warehouse schema, including dimensions and fact tables. |
| `stored_procedures.sql` | ETL logging and data-loading stored procedures. |

> These SQL files target different database contexts. Check the SQL syntax and execution instructions before running them.

## Dependencies

The notebooks use libraries including:

- Python
- Pandas
- NumPy
- PyArrow
- Requests
- urllib3
- Azure Identity
- Azure Storage SDKs
- Google Colab modules

Dependencies are installed or checked within the relevant notebooks.

## Execution

The notebooks are designed for Google Colab and Azure environments.

Recommended execution order:

1. `01_data_ingestion.ipynb`
2. `02_data_cleaning.ipynb`
3. `03_data_transformation.py` (used by the Gold ETL workflow)
4. `04_etl_pipeline.ipynb`

Configure the required Azure authentication, Colab Secrets, and storage access before execution. Refer to each notebook's configuration and setup sections for its exact prerequisites.
