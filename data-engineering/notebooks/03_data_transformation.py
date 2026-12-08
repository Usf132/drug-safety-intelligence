"""
data_transformation.py - Drug Safety project: Python transformation (silver -> gold)

The same rules were first built in SQL inside the data warehouse (DrugSafetyDW), then rebuilt here
in Python. The results were compared and they match:
  333,475 reports | 5,632 drugs | 11,928 reactions | 1,584,669 fact rows

Input (pandas DataFrames read from the silver layer, openFDA drug event data):
  reports_all : all report rows plus a drug_folder column (the drug folder the file came from)
  drugs       : suspect drugs only (drug_role == "Suspect") with rxcui and drug_class_name as the
                first element of rxcui_list and pharm_class_epc
  reactions   : report_id, reaction_seq, reaction_term

Rules: no value is invented. Impossible ages and weights become empty. Missing dates stay empty.
"""
import numpy as np
import pandas as pd

# Dates outside this range are treated as unknown (same as the data warehouse calendar).
DATE_LOW = pd.Timestamp("1990-01-01")
DATE_HIGH = pd.Timestamp("2030-12-31")


def dedupe_reports(reports_all):
    """One row per report_id.
    The same report appears in several drug folders, so we keep the copy from the
    first folder (alphabetical order), exactly like the SQL load."""
    return (reports_all.sort_values("drug_folder", kind="stable")
            .drop_duplicates("report_id", keep="first")
            .reset_index(drop=True))


def _in_range(series, low, high):
    """Numbers outside [low, high] become empty (never imputed)."""
    x = pd.to_numeric(series, errors="coerce")
    return x.where(x.between(low, high)).round(2)


def build_patient_and_case(reports):
    """dim_patient and dim_case: one row per report."""
    r = reports.copy()
    r["report_id_num"] = pd.to_numeric(r["report_id"], errors="coerce")
    r = r[r["report_id_num"].notna()].copy()
    r["report_id_num"] = r["report_id_num"].astype("int64")

    dim_patient = pd.DataFrame({
        "source_report_id": r["report_id_num"],
        "age_raw": _in_range(r["age_raw"], 0, 999),
        "age_unit_raw": r["age_unit_code"].str[:10],
        "age_years": _in_range(r["age_years"], 0, 120),
        "sex": r["sex"].map({"Male": "M", "Female": "F", "Unknown": "UNK"}),
        "weight_kg": _in_range(r["weight_kg"], 0.3, 500),
        "occp_cod": r["reporter_qualification"].str[:2],
        "reporter_country": r["reporter_country"].str[:100],
        "occr_country": r["occur_country"].str[:2],
    })

    # Outcome code from the seriousness flags: death first, then life-threatening, ...
    conditions = [r["serious_death"].eq(True), r["serious_life_threatening"].eq(True),
                  r["serious_hospitalization"].eq(True), r["serious_disabling"].eq(True),
                  r["serious_congenital"].eq(True), r["serious_other"].eq(True)]
    outcome = pd.Series(np.select(conditions, ["DE", "LT", "HO", "DS", "CA", "OT"], default=""),
                        index=r.index)

    dim_case = pd.DataFrame({
        "primaryid": r["report_id_num"],
        "caseversion": r["report_version"],
        "rept_cod": r["report_type_code"].str[:3],
        "serious": r["is_serious"],
        "death": r["serious_death"],
        "outc_cod": outcome.where(outcome != ""),
    })
    return dim_patient, dim_case


def first_item(value):
    """First element of a list column (rxcui_list, pharm_class_epc), or None."""
    try:
        return value[0] if value is not None and len(value) > 0 else None
    except TypeError:
        return None


def build_dim_drug(drugs):
    """dim_drug: one row per distinct drug (active substance, else drug name).
    `drugs` holds the suspect drugs with the columns report_id, drug_seq, drug_name_clean,
    active_substance_clean, rxcui, drug_class_name, drug_start_date, drug_end_date."""
    d = drugs.copy()
    d["rxcui"] = d["rxcui"].astype("string")
    d["drug_class_name"] = d["drug_class_name"].astype("string")
    d["name_norm"] = (d["active_substance_clean"].fillna("").str.strip()
                      .replace("", np.nan)
                      .fillna(d["drug_name_clean"].fillna("").str.strip().replace("", np.nan))
                      .str[:500])
    dim_drug = (d[d["name_norm"].notna()]
                .groupby("name_norm", as_index=False)
                .agg(rxcui=("rxcui", "min"), drug_class_name=("drug_class_name", "min")))
    dim_drug["name"] = dim_drug["name_norm"]
    return d, dim_drug


def build_dim_reaction(reactions):
    """dim_reaction: one row per distinct reaction term."""
    terms = reactions["reaction_term"].dropna().str.strip()
    return pd.DataFrame({"pt_term": terms.drop_duplicates()})


def build_fact(reports, drugs_with_names, reactions):
    """fact: one row per report x primary suspect drug x reaction.
    The primary suspect drug is the suspect drug with the smallest drug_seq in the report.
    It shows that a drug and a reaction appear together in a report, not causation."""
    ordered = drugs_with_names.sort_values(["report_id", "drug_seq"], kind="stable")
    primary = ordered.drop_duplicates("report_id", keep="first")[
        ["report_id", "name_norm", "drug_start_date", "drug_end_date"]]
    rx = reactions.dropna(subset=["reaction_term"])[["report_id", "reaction_term"]]
    return (rx.merge(primary, on="report_id", how="inner")
              .merge(reports[["report_id", "receive_date", "event_date"]],
                     on="report_id", how="inner"))


def unknown_date(series):
    x = pd.to_datetime(series, errors="coerce")
    return x.isna() | (x < DATE_LOW) | (x > DATE_HIGH)


def build_gold_tables(dim_patient, dim_case, dim_drug, dim_reaction, fact):
    """The files for the gold layer. Keys are natural keys, not warehouse surrogate keys."""
    dim_drug_out = dim_drug.rename(columns={"name_norm": "drug_name"})[
        ["drug_name", "rxcui", "drug_class_name"]]
    dim_reaction_out = dim_reaction[["pt_term"]]
    fact_out = fact.rename(columns={"name_norm": "drug_name"})[
        ["report_id", "drug_name", "reaction_term", "receive_date",
         "event_date", "drug_start_date", "drug_end_date"]]
    pairs = (fact_out.groupby(["drug_name", "reaction_term"]).size()
             .reset_index(name="report_count")
             .sort_values("report_count", ascending=False))
    return {
        "gold/dimension_tables/dim_patient.csv": dim_patient,
        "gold/dimension_tables/dim_case.csv": dim_case,
        "gold/dimension_tables/dim_drug.csv": dim_drug_out,
        "gold/dimension_tables/dim_reaction.csv": dim_reaction_out,
        "gold/fact_tables/fact_drug_safety.csv": fact_out,
        "gold/analytical_datasets/drug_reaction_pairs.csv": pairs,
    }


def validation_summary(dim_patient, dim_case, dim_drug, dim_reaction, fact):
    """Numbers to compare with the data warehouse (see the SQL queries in the notebook)."""
    p, c = dim_patient, dim_case
    return {
        "patients": len(p), "cases": len(c),
        "sex_M": int((p["sex"] == "M").sum()), "sex_F": int((p["sex"] == "F").sum()),
        "sex_UNK": int((p["sex"] == "UNK").sum()), "sex_null": int(p["sex"].isna().sum()),
        "death_true": int(c["death"].eq(True).sum()),
        "outcome_DE": int((c["outc_cod"] == "DE").sum()),
        "outcome_HO": int((c["outc_cod"] == "HO").sum()),
        "drugs": len(dim_drug), "drugs_with_rxcui": int(dim_drug["rxcui"].notna().sum()),
        "reactions": len(dim_reaction),
        "fact_rows": len(fact),
        "fact_no_event_date": int(unknown_date(fact["event_date"]).sum()),
    }
