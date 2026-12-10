# Drug Safety Intelligence Platform - Data Engineering (ETL)

Pipeline that moves openFDA drug adverse event reports from the cleaned silver layer to a data warehouse
and to the gold layer used by the machine learning work.

## Architecture

```
bronze (raw openFDA)  ->  silver (cleaned parquet)  ->  staging (stg)  ->  data warehouse (dw)
                                   |                                          |
                                   +--> notebooks (pandas / PySpark) --> gold (CSV files)
```

| Component | Name |
|---|---|
| Storage (ADLS Gen2) | `usfdata2026`, container `drugsafetyplatform` (bronze, silver, gold) |
| Azure SQL Database | server `drugsafety-sql-2026`, database `DrugSafetyDW` (free serverless tier) |
| Synapse workspace | `synws-drugsafety-2026` (pipelines, serverless SQL to read parquet) |
| Spark | not available on the student subscription, so PySpark runs locally in Colab |

## Two ways the data is processed

1. **Synapse pipeline** `pl_load_staging` (stored as JSON in the Synapse repo, folders `pipeline/` and `trigger/`):
   `copy_reports`, `copy_reactions`, `copy_drugs` read the silver parquet files through the serverless SQL pool,
   remove duplicate reports and load the `stg` tables. Then the stored procedure activity runs `etl.usp_run_all`,
   which loads the `dw` dimensions and the fact table and logs every step in `etl.run_log`.
   A daily schedule trigger is defined in Synapse.
2. **Notebooks (Colab)** read the silver files, apply the same transformation rules and write CSV files to `gold`.
   The pandas and the PySpark notebooks give the same results.

The same transformation rules were therefore built three times (SQL, pandas, PySpark) and compared.

## Transformation rules

- One report per `report_id` (the same report appears in several drug folders; the first folder is kept).
- Patient: age between 0 and 120, weight between 0.3 and 500 kg, otherwise empty. Sex becomes M, F or UNK.
- Case: outcome code from the seriousness flags (death, life-threatening, hospitalization, disabling,
  congenital anomaly, other).
- Drug: only suspect drugs; one row per distinct drug (active substance, otherwise drug name).
- Reaction: one row per distinct reaction term. MedDRA codes are not in the source and stay empty.
- Fact: one row per report x primary suspect drug x reaction. The primary suspect drug is the suspect drug with
  the smallest `drug_seq`. This shows that a drug and a reaction appear together in a report. It does not prove
  causation. Using all suspect drugs would give about 50.7 million rows, too many for the free database tier.
- Missing values are never imputed; missing dates use the unknown date key.

## Validation (SQL data warehouse = pandas = PySpark)

| Item | Value |
|---|---|
| Report rows in silver / distinct reports | 398,102 / 333,475 |
| Suspect drug rows / reaction rows | 1,971,017 / 1,601,200 |
| Distinct drugs / reactions | 5,632 / 11,928 |
| Fact rows | 1,584,669 |
| Fact rows without event date | 781,419 |

## Files

| File | Content |
|---|---|
| `ETL_pipeline_spark.ipynb` | PySpark transformation and load to `gold/spark_output/` (main notebook) |
| `ETL_pipeline_pandas.ipynb` | pandas version, loads to `gold/` |
| `data_transformation.py` | pandas transformation functions |
| `stored_procedures.sql` | `etl` schema, log table and the five stored procedures |
| `database_schema.sql` | CREATE statements of the `stg`, `dw` and `etl` schemas |
| `get_database_schema.sql` | query that generates `database_schema.sql` from the live database |

## Known limits

- The event date is missing in about half of the fact rows because it is missing in the source.
- RxNorm and drug label sources are not integrated yet.
- Full reload on every run (no incremental load).

## Security

SAS tokens are never stored in the repository. The notebooks read the token from the Colab secret `AZURE_SAS`.
