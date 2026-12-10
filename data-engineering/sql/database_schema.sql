stmt
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'dw') EXEC('CREATE SCHEMA dw');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'etl') EXEC('CREATE SCHEMA etl');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'stg') EXEC('CREATE SCHEMA stg');
"CREATE TABLE dw.dim_case (
  case_key bigint IDENTITY(1,1) NOT NULL,
  primaryid bigint NOT NULL,
  caseid bigint NULL,
  caseversion int NULL,
  is_latest_version bit NULL,
  rept_cod varchar(3) NULL,
  rpsr_cod varchar(3) NULL,
  serious bit NULL,
  death bit NULL,
  outc_cod varchar(2) NULL,
  indi_pt varchar(1000) NULL,
  patient_key bigint NOT NULL
);"
"CREATE TABLE dw.dim_date (
  date_key int NOT NULL,
  full_date date NULL,
  day_of_month int NULL,
  day_of_week int NULL,
  day_name varchar(12) NULL,
  week_of_year int NULL,
  month_number int NULL,
  month_name varchar(12) NULL,
  quarter_number int NULL,
  year_number int NULL,
  is_weekend bit NULL
);"
"CREATE TABLE dw.dim_drug (
  drug_key bigint IDENTITY(1,1) NOT NULL,
  mapping_id bigint NULL,
  rxcui varchar(12) NULL,
  name_norm varchar(500) NULL,
  name varchar(500) NULL,
  tty varchar(10) NULL,
  match_method varchar(30) NULL,
  match_score numeric(5,2) NULL,
  status varchar(15) NULL,
  reviewed_manually bit NULL,
  drug_class_id varchar(100) NULL,
  drug_class_name varchar(500) NULL,
  drug_class_type varchar(100) NULL,
  drug_class_source varchar(100) NULL,
  drug_seq int NULL,
  role_cod varchar(2) NULL,
  route varchar(50) NULL,
  dose_amt varchar(50) NULL,
  dose_unit varchar(50) NULL,
  dose_form varchar(50) NULL,
  dose_freq varchar(50) NULL,
  dechal varchar(1) NULL,
  rechal varchar(1) NULL,
  duration numeric(12,2) NULL,
  duration_unit varchar(10) NULL,
  source_id int NULL,
  source_name varchar(100) NULL,
  source_type varchar(50) NULL,
  source_url varchar(500) NULL,
  source_quarter varchar(6) NULL
);"
"CREATE TABLE dw.dim_patient (
  patient_key bigint IDENTITY(1,1) NOT NULL,
  age_raw numeric(8,2) NULL,
  age_unit_raw varchar(10) NULL,
  age_years numeric(6,2) NULL,
  sex varchar(3) NULL,
  weight_kg numeric(8,2) NULL,
  occp_cod varchar(2) NULL,
  reporter_country varchar(100) NULL,
  occr_country varchar(2) NULL,
  source_report_id bigint NULL
);"
"CREATE TABLE dw.dim_reaction (
  reaction_key bigint IDENTITY(1,1) NOT NULL,
  meddra_code varchar(30) NULL,
  pt_term varchar(500) NULL
);"
"CREATE TABLE dw.dim_record (
  record_key bigint IDENTITY(1,1) NOT NULL,
  record_type varchar(20) NULL,
  check_id bigint NULL,
  check_name varchar(100) NULL,
  table_name varchar(60) NULL,
  threshold numeric(12,4) NULL
);"
"CREATE TABLE dw.fact_drug_safety (
  fact_key bigint IDENTITY(1,1) NOT NULL,
  date_fda_key int NOT NULL,
  date_event_key int NOT NULL,
  date_start_key int NOT NULL,
  date_end_key int NOT NULL,
  drug_key bigint NOT NULL,
  reaction_key bigint NOT NULL,
  case_key bigint NOT NULL,
  record_key bigint NOT NULL,
  exposure_count int NULL,
  metric_value numeric(12,4) NULL,
  check_count int NULL,
  passed_count int NULL
);"
"CREATE TABLE etl.run_log (
  log_id bigint IDENTITY(1,1) NOT NULL,
  step_name varchar(100) NOT NULL,
  status varchar(20) NOT NULL,
  rows_affected bigint NULL,
  start_time datetime2(7) NOT NULL,
  end_time datetime2(7) NULL,
  error_message nvarchar(4000) NULL
);"
"CREATE TABLE stg.drugs (
  report_id varchar(50) NOT NULL,
  drug_seq int NOT NULL,
  drug_role_code varchar(10) NULL,
  drug_role varchar(30) NULL,
  drug_name_raw varchar(1000) NULL,
  drug_name_clean varchar(1000) NULL,
  active_substance_clean varchar(1000) NULL,
  rxcui_list nvarchar(max) NULL,
  pharm_class_epc nvarchar(max) NULL,
  pharm_class_moa nvarchar(max) NULL,
  indication_raw varchar(1000) NULL,
  route_code varchar(20) NULL,
  dosage_form_raw varchar(500) NULL,
  dose_number_raw varchar(100) NULL,
  dose_unit_code varchar(20) NULL,
  drug_start_date date NULL,
  drug_end_date date NULL,
  drug_name_parts nvarchar(max) NULL,
  active_substance_raw nvarchar(1000) NULL,
  generic_names nvarchar(max) NULL,
  brand_names nvarchar(max) NULL,
  substance_names nvarchar(max) NULL,
  action_drug_code nvarchar(50) NULL,
  drug_start_date_precision varchar(20) NULL,
  drug_end_date_precision varchar(20) NULL
);"
"CREATE TABLE stg.reactions (
  report_id varchar(50) NOT NULL,
  reaction_seq int NOT NULL,
  reaction_term varchar(500) NULL,
  meddra_version varchar(20) NULL,
  outcome_code varchar(10) NULL,
  outcome_label varchar(50) NULL
);"
"CREATE TABLE stg.reports (
  report_id varchar(50) NOT NULL,
  report_version int NULL,
  source_drug varchar(100) NULL,
  receive_date date NULL,
  receipt_date date NULL,
  transmission_date date NULL,
  event_date date NULL,
  event_date_precision varchar(10) NULL,
  report_type_code varchar(10) NULL,
  report_type varchar(50) NULL,
  is_serious bit NULL,
  serious_death bit NULL,
  serious_hospitalization bit NULL,
  serious_life_threatening bit NULL,
  serious_disabling bit NULL,
  serious_congenital bit NULL,
  serious_other bit NULL,
  occur_country varchar(10) NULL,
  primary_source_country varchar(10) NULL,
  reporter_country varchar(10) NULL,
  reporter_qualification varchar(10) NULL,
  age_years float NULL,
  age_raw varchar(20) NULL,
  age_unit_code varchar(10) NULL,
  age_group varchar(30) NULL,
  sex varchar(20) NULL,
  weight_kg float NULL,
  drug_count int NULL,
  reaction_count int NULL,
  year_month varchar(7) NULL,
  caseid bigint NULL,
  caseversion int NULL,
  is_latest_version bit NULL,
  rept_cod varchar(10) NULL,
  rpsr_cod varchar(10) NULL,
  indi_pt varchar(1000) NULL,
  fetched_at nvarchar(100) NULL,
  authority_number nvarchar(100) NULL,
  company_number nvarchar(100) NULL,
  receive_date_format_assumed bit NULL,
  age_is_missing bit NULL,
  age_out_of_range bit NULL,
  age_group_code nvarchar(50) NULL,
  sex_code nvarchar(50) NULL,
  weight_is_missing bit NULL,
  weight_out_of_range bit NULL,
  fda_duplicate_flag bit NULL,
  duplicate_count int NULL,
  duplicate_numbers nvarchar(max) NULL,
  duplicate_sources nvarchar(max) NULL,
  duplicate_number_first nvarchar(200) NULL,
  reportduplicate_raw nvarchar(max) NULL,
  duplicate_parse_failed bit NULL,
  is_large_drug_list bit NULL
);"
ALTER TABLE dw.dim_case ADD CONSTRAINT PK__dim_case__EF2DCE5F2F09638F PRIMARY KEY (case_key);
ALTER TABLE dw.dim_date ADD CONSTRAINT PK__dim_date__67370B44A30E1A6B PRIMARY KEY (date_key);
ALTER TABLE dw.dim_drug ADD CONSTRAINT PK__dim_drug__5CC0FC034594F753 PRIMARY KEY (drug_key);
ALTER TABLE dw.dim_patient ADD CONSTRAINT PK__dim_pati__EECB1911A3E74B15 PRIMARY KEY (patient_key);
ALTER TABLE dw.dim_reaction ADD CONSTRAINT PK__dim_reac__1A5C37BF98D934E5 PRIMARY KEY (reaction_key);
ALTER TABLE dw.dim_record ADD CONSTRAINT PK__dim_reco__18C690876CE850F2 PRIMARY KEY (record_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT PK__fact_dru__B231569291C72920 PRIMARY KEY (fact_key);
ALTER TABLE etl.run_log ADD CONSTRAINT PK__run_log__9E2397E0E95A1D39 PRIMARY KEY (log_id);
ALTER TABLE dw.dim_case ADD CONSTRAINT fk_case_patient FOREIGN KEY (patient_key) REFERENCES dw.dim_patient (patient_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_date_fda FOREIGN KEY (date_fda_key) REFERENCES dw.dim_date (date_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_date_event FOREIGN KEY (date_event_key) REFERENCES dw.dim_date (date_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_date_start FOREIGN KEY (date_start_key) REFERENCES dw.dim_date (date_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_date_end FOREIGN KEY (date_end_key) REFERENCES dw.dim_date (date_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_drug FOREIGN KEY (drug_key) REFERENCES dw.dim_drug (drug_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_reaction FOREIGN KEY (reaction_key) REFERENCES dw.dim_reaction (reaction_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_case FOREIGN KEY (case_key) REFERENCES dw.dim_case (case_key);
ALTER TABLE dw.fact_drug_safety ADD CONSTRAINT fk_f_record FOREIGN KEY (record_key) REFERENCES dw.dim_record (record_key);
