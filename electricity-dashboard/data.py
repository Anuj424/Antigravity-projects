"""
data.py — Load and aggregate Sample_Data.csv for ElectroDash dashboard.
All heavy loading is cached via @st.cache_data.
"""

import streamlit as st
import pandas as pd
import numpy as np
import os

CSV_PATH = os.path.join(os.path.dirname(__file__), "Sample_Data.csv")

# ─── TARIFF LABELS ────────────────────────────────────────────────────────────
TARIFF_LABELS = {
    "DS": "Domestic",
    "NDS": "Non-Domestic",
    "LT": "Low Tension",
    "HT": "High Tension",
    "PWW": "Public Water Works",
    "AGRO": "Agriculture",
    "STRT": "Street Light",
}

MONTH_ORDER = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
               "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

AGING_BINS = [(0, 3, "0-3 months"), (4, 6, "4-6 months"),
              (7, 12, "7-12 months"), (13, 24, "13-24 months"),
              (25, 9999, "24+ months")]


# ─── LOAD & CLEAN ─────────────────────────────────────────────────────────────

@st.cache_data(show_spinner="Loading data…")
def load_csv() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH, low_memory=False)
    # Strip whitespace from column names
    df.columns = df.columns.str.strip()
    # Strip whitespace from string columns
    for col in ["CIRCLE_NAME", "DIV_NAME", "SDO_NAME", "TARIFFTYPE",
                "BILL_MONTH", "NAME", "ADDRESS", "MTR_RMCD", "BILLBASIS"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
    # Numeric coercion
    for col in ["BILLED_UNIT_KWH", "BILLED_UNIT_KVAH", "CURR_CYC_CHARGES",
                "AGING", "LOAD"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    # Uppercase month for consistency
    if "BILL_MONTH" in df.columns:
        df["BILL_MONTH"] = df["BILL_MONTH"].str.upper().str[:3]
    # Aging bucket
    df["AGING_BUCKET"] = df["AGING"].apply(_aging_bucket)
    # Readable tariff label
    df["TARIFF_LABEL"] = df["TARIFFTYPE"].map(TARIFF_LABELS).fillna(df["TARIFFTYPE"])
    return df


def _aging_bucket(val):
    for lo, hi, label in AGING_BINS:
        if lo <= val <= hi:
            return label
    return "24+ months"


# ─── KPI METRICS ──────────────────────────────────────────────────────────────

def get_kpis(df: pd.DataFrame) -> dict:
    return {
        "total_consumers": int(df["ACCT_ID"].nunique()) if "ACCT_ID" in df.columns else len(df),
        "total_kwh": float(df["BILLED_UNIT_KWH"].sum()),
        "total_revenue": float(df["CURR_CYC_CHARGES"].sum()),
        "high_aging": int((df["AGING"] > 12).sum()),
    }


# ═════════════════════════════════════════════════════════════════════════════
#  1. CONSUMPTION  (Circle → Division → SDO → table)
# ═════════════════════════════════════════════════════════════════════════════

def consumption_by_circle(df):
    return (df.groupby("CIRCLE_NAME", as_index=False)["BILLED_UNIT_KWH"]
              .sum().sort_values("BILLED_UNIT_KWH", ascending=False))

def consumption_by_division(df, circle):
    sub = df[df["CIRCLE_NAME"] == circle]
    return (sub.groupby("DIV_NAME", as_index=False)["BILLED_UNIT_KWH"]
               .sum().sort_values("BILLED_UNIT_KWH", ascending=False))

def consumption_by_sdo(df, circle, division):
    sub = df[(df["CIRCLE_NAME"] == circle) & (df["DIV_NAME"] == division)]
    return (sub.groupby("SDO_NAME", as_index=False)["BILLED_UNIT_KWH"]
               .sum().sort_values("BILLED_UNIT_KWH", ascending=False))

def consumption_detail(df, circle, division):
    sub = df[(df["CIRCLE_NAME"] == circle) & (df["DIV_NAME"] == division)]
    cols = ["ACCT_ID", "NAME", "SDO_NAME", "TARIFF_LABEL", "LOAD",
            "BILLED_UNIT_KWH", "CURR_CYC_CHARGES", "BILL_MONTH", "BILL_YEAR"]
    return sub[[c for c in cols if c in sub.columns]].head(200)


# ═════════════════════════════════════════════════════════════════════════════
#  2. REVENUE  (Month → Circle → table)
# ═════════════════════════════════════════════════════════════════════════════

def revenue_by_month(df):
    agg = (df.groupby("BILL_MONTH", as_index=False)["CURR_CYC_CHARGES"]
             .sum())
    # Force calendar order
    agg["_sort"] = agg["BILL_MONTH"].apply(
        lambda m: MONTH_ORDER.index(m) if m in MONTH_ORDER else 99)
    return agg.sort_values("_sort").drop(columns=["_sort"])

def revenue_by_circle(df, month):
    sub = df[df["BILL_MONTH"] == month]
    return (sub.groupby("CIRCLE_NAME", as_index=False)["CURR_CYC_CHARGES"]
               .sum().sort_values("CURR_CYC_CHARGES", ascending=False))

def revenue_detail(df, month, circle):
    sub = df[(df["BILL_MONTH"] == month) & (df["CIRCLE_NAME"] == circle)]
    cols = ["ACCT_ID", "NAME", "SDO_NAME", "TARIFF_LABEL",
            "BILLED_UNIT_KWH", "CURR_CYC_CHARGES", "AGING"]
    return sub[[c for c in cols if c in sub.columns]].head(200)


# ═════════════════════════════════════════════════════════════════════════════
#  3. CONSUMER DEMOGRAPHICS  (Tariff → Circle → table)
# ═════════════════════════════════════════════════════════════════════════════

def consumers_by_tariff(df):
    return (df.groupby("TARIFF_LABEL", as_index=False)
              .agg(Count=("ACCT_ID", "count"))
              .sort_values("Count", ascending=False))

def consumers_by_circle(df, tariff_label):
    sub = df[df["TARIFF_LABEL"] == tariff_label]
    return (sub.groupby("CIRCLE_NAME", as_index=False)
               .agg(Count=("ACCT_ID", "count"))
               .sort_values("Count", ascending=False))

def consumer_detail(df, tariff_label, circle):
    sub = df[(df["TARIFF_LABEL"] == tariff_label) & (df["CIRCLE_NAME"] == circle)]
    cols = ["ACCT_ID", "NAME", "DIV_NAME", "SDO_NAME", "LOAD",
            "BILLED_UNIT_KWH", "CURR_CYC_CHARGES", "AGING"]
    return sub[[c for c in cols if c in sub.columns]].head(200)


# ═════════════════════════════════════════════════════════════════════════════
#  4. PAYMENT AGING  (Bucket → Circle → table)
# ═════════════════════════════════════════════════════════════════════════════

def aging_overview(df):
    return (df.groupby("AGING_BUCKET", as_index=False)
              .agg(Count=("ACCT_ID", "count"))
              .sort_values("Count", ascending=False))

def aging_by_circle(df, bucket):
    sub = df[df["AGING_BUCKET"] == bucket]
    return (sub.groupby("CIRCLE_NAME", as_index=False)
               .agg(Count=("ACCT_ID", "count"),
                    Total_Charges=("CURR_CYC_CHARGES", "sum"))
               .sort_values("Count", ascending=False))

def aging_detail(df, bucket, circle):
    sub = df[(df["AGING_BUCKET"] == bucket) & (df["CIRCLE_NAME"] == circle)]
    cols = ["ACCT_ID", "NAME", "DIV_NAME", "SDO_NAME", "TARIFF_LABEL",
            "BILLED_UNIT_KWH", "CURR_CYC_CHARGES", "AGING"]
    return sub[[c for c in cols if c in sub.columns]].head(200)
