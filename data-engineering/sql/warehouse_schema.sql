-- =====================================================
-- Drug Safety Data Warehouse (T-SQL / Azure SQL Database)
-- =====================================================

-- 0. Create Schema
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'dw')
    EXEC('CREATE SCHEMA dw');

-- =====================================================
-- 1. Dimension Tables
-- =====================================================

CREATE TABLE dw.dim_date (
    date_key        INT         NOT NULL PRIMARY KEY,  -- YYYYMMDD; 0 represents unknown
    full_date       DATE        NULL,
    day_of_month    INT         NULL,
    day_of_week     INT         NULL,
    day_name        VARCHAR(12) NULL,
    week_of_year    INT         NULL,
    month_number    INT         NULL,
    month_name      VARCHAR(12) NULL,
    quarter_number  INT         NULL,
    year_number     INT         NULL,
    is_weekend      BIT         NULL
);

CREATE TABLE dw.dim_patient (
    patient_key       BIGINT IDENTITY(1,1) PRIMARY KEY,
    source_report_id  BIGINT      NULL,
    age_raw           NUMERIC(8,2) NULL,
    age_unit_raw      VARCHAR(10)  NULL,
    age_years         NUMERIC(6,2) NULL,
    sex               VARCHAR(3)   NULL,
    weight_kg         NUMERIC(8,2) NULL,
    occp_cod          VARCHAR(2)   NULL,
    reporter_country  VARCHAR(100) NULL,
    occr_country      VARCHAR(2)   NULL
);

CREATE TABLE dw.dim_drug (
    drug_key            BIGINT IDENTITY(1,1) PRIMARY KEY,

    -- Drug identification and mapping
    mapping_id          BIGINT        NULL,
    rxcui               VARCHAR(12)   NULL,
    name_norm           VARCHAR(500)  NULL,
    name                VARCHAR(500)  NULL,
    tty                 VARCHAR(10)   NULL,
    match_method        VARCHAR(30)   NULL,
    match_score         NUMERIC(5,2)  NULL,
    status              VARCHAR(15)   NULL,
    reviewed_manually   BIT           NULL,

    -- Drug classification
    drug_class_id       VARCHAR(100)  NULL,
    drug_class_name     VARCHAR(500)  NULL,
    drug_class_type     VARCHAR(100)  NULL,
    drug_class_source   VARCHAR(100)  NULL,

    -- Drug administration details
    drug_seq            INT           NULL,
    role_cod            VARCHAR(2)    NULL,
    route               VARCHAR(50)   NULL,
    dose_amt            VARCHAR(50)   NULL,
    dose_unit           VARCHAR(50)   NULL,
    dose_form           VARCHAR(50)   NULL,
    dose_freq           VARCHAR(50)   NULL,
    dechal              VARCHAR(1)    NULL,
    rechal              VARCHAR(1)    NULL,
    duration            NUMERIC(12,2) NULL,
    duration_unit       VARCHAR(10)   NULL,

    -- Source metadata
    source_id           INT           NULL,
    source_name         VARCHAR(100)  NULL,
    source_type         VARCHAR(50)   NULL,
    source_url          VARCHAR(500)  NULL,
    source_quarter      VARCHAR(6)    NULL
);

CREATE TABLE dw.dim_reaction (
    reaction_key  BIGINT IDENTITY(1,1) PRIMARY KEY,
    meddra_code   VARCHAR(30)  NULL,
    pt_term       VARCHAR(500) NULL
);

CREATE TABLE dw.dim_record (
    record_key   BIGINT IDENTITY(1,1) PRIMARY KEY,
    record_type  VARCHAR(20)   NULL,
    check_id     BIGINT        NULL,
    check_name   VARCHAR(100)  NULL,
    table_name   VARCHAR(60)   NULL,
    threshold    NUMERIC(12,4) NULL
);

CREATE TABLE dw.dim_case (
    case_key           BIGINT IDENTITY(1,1) PRIMARY KEY,
    primaryid          BIGINT        NOT NULL,
    caseid             BIGINT        NULL,
    caseversion        INT           NULL,
    is_latest_version  BIT           NULL,
    rept_cod           VARCHAR(3)    NULL,
    rpsr_cod           VARCHAR(3)    NULL,
    serious            BIT           NULL,
    death              BIT           NULL,
    outc_cod           VARCHAR(2)    NULL,
    indi_pt            VARCHAR(1000) NULL,
    patient_key        BIGINT        NOT NULL DEFAULT -1,

    CONSTRAINT uq_case_primaryid UNIQUE (primaryid),
    CONSTRAINT fk_case_patient FOREIGN KEY (patient_key)
        REFERENCES dw.dim_patient(patient_key)
);

-- =====================================================
-- 2. Initialize Unknown Members
-- =====================================================

-- Insert the default unknown date member.
INSERT INTO dw.dim_date (date_key) VALUES (0);

-- Insert the default unknown patient member.
SET IDENTITY_INSERT dw.dim_patient ON;
INSERT INTO dw.dim_patient (patient_key, sex) VALUES (-1, 'UNK');
SET IDENTITY_INSERT dw.dim_patient OFF;

-- Insert the default unknown case member.
SET IDENTITY_INSERT dw.dim_case ON;
INSERT INTO dw.dim_case (case_key, primaryid, patient_key)
VALUES (-1, -1, -1);
SET IDENTITY_INSERT dw.dim_case OFF;

-- Insert the default unknown drug member.
SET IDENTITY_INSERT dw.dim_drug ON;
INSERT INTO dw.dim_drug (drug_key, name) VALUES (-1, 'Unknown');
SET IDENTITY_INSERT dw.dim_drug OFF;

-- Insert the default unknown reaction member.
SET IDENTITY_INSERT dw.dim_reaction ON;
INSERT INTO dw.dim_reaction (reaction_key, pt_term)
VALUES (-1, 'Unknown');
SET IDENTITY_INSERT dw.dim_reaction OFF;

-- Insert the default unknown record member.
SET IDENTITY_INSERT dw.dim_record ON;
INSERT INTO dw.dim_record (record_key, record_type)
VALUES (-1, 'Unknown');
SET IDENTITY_INSERT dw.dim_record OFF;

-- =====================================================
-- 3. Fact Table
-- =====================================================

CREATE TABLE dw.fact_drug_safety (
    fact_key        BIGINT IDENTITY(1,1) PRIMARY KEY,
    date_fda_key    INT    NOT NULL DEFAULT 0,
    date_event_key  INT    NOT NULL DEFAULT 0,
    date_start_key  INT    NOT NULL DEFAULT 0,
    date_end_key    INT    NOT NULL DEFAULT 0,
    drug_key        BIGINT NOT NULL DEFAULT -1,
    reaction_key    BIGINT NOT NULL DEFAULT -1,
    case_key        BIGINT NOT NULL DEFAULT -1,
    record_key      BIGINT NOT NULL DEFAULT -1,
    exposure_count  INT           NULL,
    metric_value    NUMERIC(12,4) NULL,
    check_count     INT           NULL,
    passed_count    INT           NULL,

    CONSTRAINT fk_f_date_fda
        FOREIGN KEY (date_fda_key) REFERENCES dw.dim_date(date_key),

    CONSTRAINT fk_f_date_event
        FOREIGN KEY (date_event_key) REFERENCES dw.dim_date(date_key),

    CONSTRAINT fk_f_date_start
        FOREIGN KEY (date_start_key) REFERENCES dw.dim_date(date_key),

    CONSTRAINT fk_f_date_end
        FOREIGN KEY (date_end_key) REFERENCES dw.dim_date(date_key),

    CONSTRAINT fk_f_drug
        FOREIGN KEY (drug_key) REFERENCES dw.dim_drug(drug_key),

    CONSTRAINT fk_f_reaction
        FOREIGN KEY (reaction_key) REFERENCES dw.dim_reaction(reaction_key),

    CONSTRAINT fk_f_case
        FOREIGN KEY (case_key) REFERENCES dw.dim_case(case_key),

    CONSTRAINT fk_f_record
        FOREIGN KEY (record_key) REFERENCES dw.dim_record(record_key)
);

-- =====================================================
-- 4. Fact Table Indexes
-- =====================================================

CREATE INDEX ix_f_drug
    ON dw.fact_drug_safety(drug_key);

CREATE INDEX ix_f_reaction
    ON dw.fact_drug_safety(reaction_key);

CREATE INDEX ix_f_case
    ON dw.fact_drug_safety(case_key);

CREATE INDEX ix_f_record
    ON dw.fact_drug_safety(record_key);
