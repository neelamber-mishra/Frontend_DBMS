# src/modules/m30/db.py
"""
MongoDB database layer for Module 30: Time-Series Patient Health Data System.
Adapted to the existing medicare_db schema.
Collections: time_series, patterns, trends, seasonality
"""

import os
import streamlit as st
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from datetime import datetime, timedelta
from dotenv import load_dotenv
import statistics

# ─── Load .env ────────────────────────────────────────────────────────────────
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env"))

# ─── Connection ───────────────────────────────────────────────────────────────

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("MONGO_DB_NAME", "medicare_db")

METRICS = ["HeartRate", "SystolicBP", "DiastolicBP", "Temperature"]


@st.cache_resource
def get_client():
    """Return a cached MongoClient instance."""
    client = MongoClient(MONGO_URI)
    try:
        client.admin.command("ping")
    except ConnectionFailure:
        st.error("❌ Could not connect to MongoDB. Check your connection string.")
        return None
    return client


def get_db():
    """Return the database handle."""
    client = get_client()
    if client is None:
        return None
    return client[DB_NAME]


# ─── Collection accessors ─────────────────────────────────────────────────────

def col_time_series():
    return get_db()["time_series"]

def col_patterns():
    return get_db()["patterns"]

def col_trends():
    return get_db()["trends"]

def col_seasonality():
    return get_db()["seasonality"]


# ─── Read helpers ─────────────────────────────────────────────────────────────

def get_distinct_series_ids():
    """Return sorted list of unique Series_IDs."""
    return sorted(col_time_series().distinct("Series_ID"))


def get_distinct_patient_ids():
    """Return sorted list of unique Patient_IDs."""
    return sorted(col_time_series().distinct("Patient_ID"))


def get_time_series_by_series_id(series_id: str, limit: int = 0):
    """Return time-series docs for a given Series_ID, sorted by Timestamp."""
    cursor = col_time_series().find(
        {"Series_ID": series_id}, {"_id": 0}
    ).sort("Timestamp", 1)
    if limit:
        cursor = cursor.limit(limit)
    return list(cursor)


def get_time_series_by_patient(patient_id: str, limit: int = 500):
    """Return time-series docs for a given Patient_ID."""
    return list(
        col_time_series()
        .find({"Patient_ID": patient_id}, {"_id": 0})
        .sort("Timestamp", 1)
        .limit(limit)
    )


def get_all_time_series_sample(limit: int = 100):
    """Return a sample of time-series docs."""
    return list(col_time_series().find({}, {"_id": 0}).limit(limit))


def get_all_patterns():
    return list(col_patterns().find({}, {"_id": 0}))


def get_patterns_by_series(series_id: str):
    return list(col_patterns().find({"Series_ID": series_id}, {"_id": 0}))


def get_all_trends():
    return list(col_trends().find({}, {"_id": 0}))


def get_trends_by_series(series_id: str):
    return list(col_trends().find({"Series_ID": series_id}, {"_id": 0}))


def get_all_seasonality():
    return list(col_seasonality().find({}, {"_id": 0}))


def get_seasonality_by_series(series_id: str):
    return list(col_seasonality().find({"Series_ID": series_id}, {"_id": 0}))


# ─── Collection stats ────────────────────────────────────────────────────────

def get_collection_stats():
    """Return document counts for all 4 collections."""
    db = get_db()
    if db is None:
        return {"time_series": 0, "patterns": 0, "trends": 0, "seasonality": 0}
    return {
        "time_series": col_time_series().count_documents({}),
        "patterns": col_patterns().count_documents({}),
        "trends": col_trends().count_documents({}),
        "seasonality": col_seasonality().count_documents({}),
    }


# ─── Aggregation Pipelines ───────────────────────────────────────────────────

def agg_moving_average(series_id: str, metric: str = "HeartRate", window: int = 5):
    """Compute a simple moving average for a given metric over a series."""
    docs = get_time_series_by_series_id(series_id)
    if not docs:
        return []
    values = [d.get(metric) for d in docs if d.get(metric) is not None]
    timestamps = [d.get("Timestamp") for d in docs if d.get(metric) is not None]
    ma = []
    for i in range(len(values)):
        start = max(0, i - window + 1)
        avg = statistics.mean(values[start : i + 1])
        ma.append({
            "Timestamp": timestamps[i],
            "Value": values[i],
            "Moving_Avg": round(avg, 2),
        })
    return ma


def agg_rate_of_change(series_id: str, metric: str = "HeartRate"):
    """Compute rate-of-change between consecutive data points for a metric."""
    docs = get_time_series_by_series_id(series_id)
    if not docs:
        return []
    values = [(d.get("Timestamp"), d.get(metric)) for d in docs if d.get(metric) is not None]
    roc = []
    for i in range(1, len(values)):
        prev_val = values[i - 1][1]
        curr_val = values[i][1]
        change = round(curr_val - prev_val, 2)
        pct = round((change / prev_val) * 100, 2) if prev_val != 0 else 0
        roc.append({
            "Timestamp": values[i][0],
            "Value": curr_val,
            "Change": change,
            "Pct_Change": pct,
        })
    return roc


def agg_anomaly_detection(series_id: str, metric: str = "HeartRate", sigma: float = 2.0):
    """Detect anomalies: values beyond mean ± sigma*std for a given metric."""
    docs = get_time_series_by_series_id(series_id)
    if not docs:
        return [], 0, 0
    values = [(d.get("Timestamp"), d.get(metric)) for d in docs if d.get(metric) is not None]
    if len(values) < 2:
        return [], 0, 0
    vals = [v[1] for v in values]
    mean = statistics.mean(vals)
    std = statistics.stdev(vals)
    lower = mean - sigma * std
    upper = mean + sigma * std
    anomalies = []
    for ts, val in values:
        anomalies.append({
            "Timestamp": ts,
            "Value": val,
            "Is_Anomaly": val < lower or val > upper,
            "Lower_Bound": round(lower, 2),
            "Upper_Bound": round(upper, 2),
        })
    return anomalies, round(mean, 2), round(std, 2)


def agg_pattern_frequency():
    """Aggregate pattern counts grouped by Pattern_Type."""
    pipeline = [
        {"$group": {"_id": "$Pattern_Type", "count": {"$sum": 1},
                     "avg_significance": {"$avg": "$Significance_Score"}}},
        {"$sort": {"count": -1}},
    ]
    return list(col_patterns().aggregate(pipeline))


def agg_trend_summary():
    """Aggregate trend direction counts."""
    pipeline = [
        {"$group": {"_id": "$Direction", "count": {"$sum": 1},
                     "avg_slope": {"$avg": "$Slope_Value"}}},
        {"$sort": {"count": -1}},
    ]
    return list(col_trends().aggregate(pipeline))


def agg_series_count_by_frequency():
    """Count time-series grouped by Frequency."""
    pipeline = [
        {"$group": {"_id": "$Frequency", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    return list(col_time_series().aggregate(pipeline))


def agg_series_count_by_patient():
    """Count time-series records per Patient_ID."""
    pipeline = [
        {"$group": {"_id": "$Patient_ID", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    return list(col_time_series().aggregate(pipeline))


def agg_anomaly_count_by_series():
    """Count anomalies per Series_ID."""
    pipeline = [
        {"$match": {"IsAnomaly": True}},
        {"$group": {"_id": "$Series_ID", "anomaly_count": {"$sum": 1}}},
        {"$sort": {"anomaly_count": -1}},
    ]
    return list(col_time_series().aggregate(pipeline))


def agg_avg_vitals_by_patient(patient_id: str):
    """Get average vitals for a patient."""
    pipeline = [
        {"$match": {"Patient_ID": patient_id}},
        {"$group": {
            "_id": "$Patient_ID",
            "avg_heart_rate": {"$avg": "$HeartRate"},
            "avg_systolic": {"$avg": "$SystolicBP"},
            "avg_diastolic": {"$avg": "$DiastolicBP"},
            "avg_temp": {"$avg": "$Temperature"},
            "total_records": {"$sum": 1},
            "anomaly_count": {"$sum": {"$cond": ["$IsAnomaly", 1, 0]}},
        }},
    ]
    results = list(col_time_series().aggregate(pipeline))
    return results[0] if results else None


def agg_prediction_trend(series_id: str, metric: str = "HeartRate", forecast_steps: int = 10):
    """Simple linear-regression forecast based on data points."""
    docs = get_time_series_by_series_id(series_id)
    if not docs:
        return [], []
    values = [(d.get("Timestamp"), d.get(metric)) for d in docs if d.get(metric) is not None]
    if len(values) < 2:
        return [], []

    vals = [v[1] for v in values]
    n = len(vals)

    # Simple linear regression: y = mx + b
    x_mean = (n - 1) / 2
    y_mean = statistics.mean(vals)
    numerator = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(vals))
    denominator = sum((i - x_mean) ** 2 for i in range(n))
    slope = numerator / denominator if denominator != 0 else 0
    intercept = y_mean - slope * x_mean

    actual = [{"Timestamp": ts, "Value": val} for ts, val in values]

    # Determine time delta between points
    if len(values) >= 2:
        ts0 = values[0][0]
        ts1 = values[1][0]
        if isinstance(ts0, datetime) and isinstance(ts1, datetime):
            delta = ts1 - ts0
        else:
            delta = timedelta(hours=1)
    else:
        delta = timedelta(hours=1)

    last_ts = values[-1][0]
    if not isinstance(last_ts, datetime):
        last_ts = datetime.now()

    predicted = []
    for step in range(1, forecast_steps + 1):
        future_val = round(slope * (n - 1 + step) + intercept, 2)
        future_ts = last_ts + delta * step
        predicted.append({
            "Timestamp": future_ts,
            "Value": future_val,
            "Type": "predicted",
        })
    return actual, predicted
