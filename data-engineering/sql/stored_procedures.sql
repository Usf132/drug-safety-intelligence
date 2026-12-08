-- ============================================================================
-- Drug Safety DW - ETL logging table and stored procedures (stored_procedures.sql)
-- Database: DrugSafetyDW (Azure SQL Database, server drugsafety-sql-2026)
--
-- How to run: run each BLOCK on its own, in order (A, B, C, D, E, F).
-- In the Azure portal query editor, paste one block, run it, then clear the window.
-- (In SSMS or Azure Data Studio, put GO between blocks.)
--
-- Flow: stg.* (staging, loaded by the Synapse pipeline) -> dw.* (dimensions and fact)
-- Logging: every step writes to etl.run_log (Started, Succeeded or Failed).
-- Entry point: etl.usp_run_all (called by the Synapse pipeline pl_load_staging)
-- ============================================================================


-- ===== BLOCK A: schema, log table, permission for the Synapse workspace =====
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'etl')
  EXEC('CREATE SCHEMA etl');

IF OBJECT_ID('etl.run_log') IS NULL
  CREATE TABLE etl.run_log (
    log_id bigint IDENTITY(1,1) PRIMARY KEY,
    step_name varchar(100) NOT NULL,
    status varchar(20) NOT NULL,
    rows_affected bigint NULL,
    start_time datetime2 NOT NULL,
    end_time datetime2 NULL,
    error_message nvarchar(4000) NULL
  );

GRANT EXECUTE ON SCHEMA::etl TO [synws-drugsafety-2026];


-- ===== BLOCK B: procedure 1 - write "step started" to the log =====
CREATE OR ALTER PROCEDURE etl.usp_log_start
  @step varchar(100), @log_id bigint OUTPUT
AS
BEGIN
  SET NOCOUNT ON;
  INSERT INTO etl.run_log (step_name, status, start_time)
  VALUES (@step, 'Started', SYSUTCDATETIME());
  SET @log_id = SCOPE_IDENTITY();
END;


-- ===== BLOCK C: procedure 2 - write the result of a step to the log =====
CREATE OR ALTER PROCEDURE etl.usp_log_end
  @log_id bigint, @status varchar(20), @rows bigint = NULL, @err nvarchar(4000) = NULL
AS
BEGIN
  SET NOCOUNT ON;
  UPDATE etl.run_log
  SET status = @status, rows_affected = @rows,
      end_time = SYSUTCDATETIME(), error_message = @err
  WHERE log_id = @log_id;
END;


-- ===== BLOCK D: procedure 3 - load the five dimensions (insert new rows only) =====
CREATE OR ALTER PROCEDURE etl.usp_load_dimensions
AS
BEGIN
  SET NOCOUNT ON;
  DECLARE @log bigint, @rows bigint;
  BEGIN TRY

    -- dim_date: calendar from 1990-01-01 to 2030-12-31
    EXEC etl.usp_log_start 'dim_date', @log OUTPUT;
    ;WITH n AS (
      SELECT TOP (DATEDIFF(DAY, '1990-01-01', '2030-12-31') + 1)
             ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS i
      FROM sys.all_objects a CROSS JOIN sys.all_objects b
    ),
    d AS (SELECT DATEADD(DAY, i, CAST('1990-01-01' AS date)) AS dt FROM n)
    INSERT INTO dw.dim_date (date_key, full_date, day_of_month, day_of_week, day_name,
           week_of_year, month_number, month_name, quarter_number, year_number, is_weekend)
    SELECT CONVERT(int, CONVERT(char(8), dt, 112)), dt, DAY(dt), DATEPART(WEEKDAY, dt),
           DATENAME(WEEKDAY, dt), DATEPART(ISO_WEEK, dt), MONTH(dt), DATENAME(MONTH, dt),
           DATEPART(QUARTER, dt), YEAR(dt),
           CASE WHEN DATENAME(WEEKDAY, dt) IN ('Saturday', 'Sunday') THEN 1 ELSE 0 END
    FROM d
    WHERE NOT EXISTS (SELECT 1 FROM dw.dim_date t
                      WHERE t.date_key = CONVERT(int, CONVERT(char(8), d.dt, 112)));
    SET @rows = @@ROWCOUNT;
    EXEC etl.usp_log_end @log, 'Succeeded', @rows;

    -- dim_patient: one row per report; impossible ages and weights become NULL
    EXEC etl.usp_log_start 'dim_patient', @log OUTPUT;
    INSERT INTO dw.dim_patient (age_raw, age_unit_raw, age_years, sex, weight_kg,
           occp_cod, reporter_country, occr_country, source_report_id)
    SELECT
      CASE WHEN TRY_CAST(r.age_raw AS decimal(18,2)) BETWEEN 0 AND 999
           THEN TRY_CAST(r.age_raw AS decimal(9,2)) END,
      LEFT(r.age_unit_code, 10),
      CASE WHEN r.age_years BETWEEN 0 AND 120 THEN CAST(r.age_years AS decimal(9,2)) END,
      CASE r.sex WHEN 'Male' THEN 'M' WHEN 'Female' THEN 'F' WHEN 'Unknown' THEN 'UNK' END,
      CASE WHEN r.weight_kg BETWEEN 0.3 AND 500 THEN CAST(r.weight_kg AS decimal(9,2)) END,
      LEFT(r.reporter_qualification, 2),
      LEFT(r.reporter_country, 100),
      LEFT(r.occur_country, 2),
      TRY_CAST(r.report_id AS bigint)
    FROM stg.reports r
    WHERE TRY_CAST(r.report_id AS bigint) IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM dw.dim_patient p
                      WHERE p.source_report_id = TRY_CAST(r.report_id AS bigint));
    SET @rows = @@ROWCOUNT;
    EXEC etl.usp_log_end @log, 'Succeeded', @rows;

    -- dim_case: one row per report, linked to its patient row;
    -- outc_cod is derived from the seriousness flags (death first, then life-threatening, ...)
    EXEC etl.usp_log_start 'dim_case', @log OUTPUT;
    INSERT INTO dw.dim_case (primaryid, caseid, caseversion, is_latest_version, rept_cod,
           rpsr_cod, serious, death, outc_cod, indi_pt, patient_key)
    SELECT TRY_CAST(r.report_id AS bigint), NULL, r.report_version, NULL,
           LEFT(r.report_type_code, 3), NULL, r.is_serious, r.serious_death,
           CASE WHEN r.serious_death = 1 THEN 'DE'
                WHEN r.serious_life_threatening = 1 THEN 'LT'
                WHEN r.serious_hospitalization = 1 THEN 'HO'
                WHEN r.serious_disabling = 1 THEN 'DS'
                WHEN r.serious_congenital = 1 THEN 'CA'
                WHEN r.serious_other = 1 THEN 'OT' END,
           NULL, p.patient_key
    FROM stg.reports r
    JOIN dw.dim_patient p ON p.source_report_id = TRY_CAST(r.report_id AS bigint)
    WHERE TRY_CAST(r.report_id AS bigint) IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM dw.dim_case c
                      WHERE c.primaryid = TRY_CAST(r.report_id AS bigint));
    SET @rows = @@ROWCOUNT;
    EXEC etl.usp_log_end @log, 'Succeeded', @rows;

    -- dim_drug: one row per distinct drug (active substance, else drug name);
    -- rxcui and class are the first value of the openFDA lists
    EXEC etl.usp_log_start 'dim_drug', @log OUTPUT;
    ;WITH s AS (
      SELECT
        LEFT(COALESCE(NULLIF(LTRIM(RTRIM(d.active_substance_clean)), ''),
                      NULLIF(LTRIM(RTRIM(d.drug_name_clean)), '')), 500) AS name_norm,
        CASE WHEN ISJSON(d.rxcui_list) = 1
             THEN LEFT(JSON_VALUE(d.rxcui_list, '$[0]'), 12) END AS rxcui,
        CASE WHEN ISJSON(d.pharm_class_epc) = 1
             THEN LEFT(JSON_VALUE(d.pharm_class_epc, '$[0]'), 500) END AS drug_class_name
      FROM stg.drugs d
    ),
    g AS (
      SELECT name_norm, MIN(rxcui) AS rxcui, MIN(drug_class_name) AS drug_class_name
      FROM s WHERE name_norm IS NOT NULL GROUP BY name_norm
    )
    INSERT INTO dw.dim_drug (rxcui, name_norm, name, match_method, status,
           drug_class_name, drug_class_type, drug_class_source, source_name)
    SELECT g.rxcui, g.name_norm, g.name_norm,
           CASE WHEN g.rxcui IS NOT NULL THEN 'openfda_rxcui' END,
           CASE WHEN g.rxcui IS NOT NULL THEN 'mapped' ELSE 'unmapped' END,
           g.drug_class_name,
           CASE WHEN g.drug_class_name IS NOT NULL THEN 'EPC' END,
           CASE WHEN g.drug_class_name IS NOT NULL THEN 'openFDA' END,
           'openFDA drug event'
    FROM g
    WHERE NOT EXISTS (SELECT 1 FROM dw.dim_drug t WHERE t.name_norm = g.name_norm);
    SET @rows = @@ROWCOUNT;
    EXEC etl.usp_log_end @log, 'Succeeded', @rows;

    -- dim_reaction: one row per distinct reaction term (MedDRA code is not in the source)
    EXEC etl.usp_log_start 'dim_reaction', @log OUTPUT;
    INSERT INTO dw.dim_reaction (meddra_code, pt_term)
    SELECT NULL, x.reaction_term
    FROM (SELECT DISTINCT reaction_term FROM stg.reactions
          WHERE reaction_term IS NOT NULL) x
    WHERE NOT EXISTS (SELECT 1 FROM dw.dim_reaction t WHERE t.pt_term = x.reaction_term);
    SET @rows = @@ROWCOUNT;
    EXEC etl.usp_log_end @log, 'Succeeded', @rows;

  END TRY
  BEGIN CATCH
    DECLARE @msg nvarchar(4000) = ERROR_MESSAGE();
    EXEC etl.usp_log_end @log, 'Failed', NULL, @msg;
    THROW;
  END CATCH
END;


-- ===== BLOCK E: procedure 4 - load the fact table (full reload) =====
-- Grain: one row per report x primary suspect drug x reaction.
-- Primary suspect drug = the suspect drug with the smallest drug_seq in the report.
-- It shows that a drug and a reaction appear together in a report, not causation.
-- Missing dates and unknown values use the default (unknown) key of each dimension.
CREATE OR ALTER PROCEDURE etl.usp_load_fact
AS
BEGIN
  SET NOCOUNT ON;
  DECLARE @log bigint, @rows bigint;
  BEGIN TRY
    EXEC etl.usp_log_start 'fact_drug_safety', @log OUTPUT;

    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_dim_reaction_term')
      CREATE INDEX ix_dim_reaction_term ON dw.dim_reaction (pt_term);
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_dim_drug_name')
      CREATE INDEX ix_dim_drug_name ON dw.dim_drug (name_norm);
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_dim_case_primaryid')
      CREATE INDEX ix_dim_case_primaryid ON dw.dim_case (primaryid);

    DECLARE @rec bigint = (SELECT MIN(record_key) FROM dw.dim_record);
    DECLARE @unk_drug bigint = (SELECT MIN(drug_key) FROM dw.dim_drug);
    DECLARE @unk_date int = (SELECT MIN(date_key) FROM dw.dim_date);

    TRUNCATE TABLE dw.fact_drug_safety;

    ;WITH ps AS (
      SELECT d.report_id,
             LEFT(COALESCE(NULLIF(LTRIM(RTRIM(d.active_substance_clean)), ''),
                           NULLIF(LTRIM(RTRIM(d.drug_name_clean)), '')), 500) AS name_norm,
             d.drug_start_date, d.drug_end_date,
             ROW_NUMBER() OVER (PARTITION BY d.report_id ORDER BY d.drug_seq) AS rn
      FROM stg.drugs d
    )
    INSERT INTO dw.fact_drug_safety (date_fda_key, date_event_key, date_start_key,
           date_end_key, drug_key, reaction_key, case_key, record_key,
           exposure_count, metric_value, check_count, passed_count)
    SELECT ISNULL(f.date_key, @unk_date), ISNULL(e.date_key, @unk_date),
           ISNULL(s.date_key, @unk_date), ISNULL(en.date_key, @unk_date),
           ISNULL(dd.drug_key, @unk_drug), dr.reaction_key, c.case_key, @rec,
           1, NULL, NULL, NULL
    FROM ps
    JOIN stg.reports r ON r.report_id = ps.report_id
    JOIN dw.dim_case c ON c.primaryid = TRY_CAST(ps.report_id AS bigint)
    JOIN stg.reactions x ON x.report_id = ps.report_id
    JOIN dw.dim_reaction dr ON dr.pt_term = x.reaction_term
    LEFT JOIN dw.dim_drug dd ON dd.name_norm = ps.name_norm
    LEFT JOIN dw.dim_date f ON f.full_date = r.receive_date
    LEFT JOIN dw.dim_date e ON e.full_date = r.event_date
    LEFT JOIN dw.dim_date s ON s.full_date = ps.drug_start_date
    LEFT JOIN dw.dim_date en ON en.full_date = ps.drug_end_date
    WHERE ps.rn = 1;
    SET @rows = @@ROWCOUNT;
    EXEC etl.usp_log_end @log, 'Succeeded', @rows;
  END TRY
  BEGIN CATCH
    DECLARE @msg nvarchar(4000) = ERROR_MESSAGE();
    EXEC etl.usp_log_end @log, 'Failed', NULL, @msg;
    THROW;
  END CATCH
END;


-- ===== BLOCK F: procedure 5 - run everything in order (called by the pipeline) =====
CREATE OR ALTER PROCEDURE etl.usp_run_all
AS
BEGIN
  SET NOCOUNT ON;
  EXEC etl.usp_load_dimensions;
  EXEC etl.usp_load_fact;
END;


-- ===== Test and check =====
-- EXEC etl.usp_run_all;
-- SELECT * FROM etl.run_log ORDER BY log_id DESC;
-- Expected on a rerun: the five dimensions insert 0 rows; fact_drug_safety = 1,584,669 rows.
