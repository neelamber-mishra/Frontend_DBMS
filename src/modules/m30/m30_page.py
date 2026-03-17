# src/modules/m30/m30_page.py
"""
Streamlit page for Module 30: Time-Series Patient Health Data System.
Full-featured UI with 6 tabs backed by MongoDB (medicare_db).
"""

import streamlit as st
import pandas as pd
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from src.modules.m30.db import (
    METRICS,
    get_collection_stats,
    get_distinct_series_ids,
    get_distinct_patient_ids,
    get_time_series_by_series_id,
    get_time_series_by_patient,
    get_all_time_series_sample,
    get_all_patterns,
    get_all_trends,
    get_all_seasonality,
    get_patterns_by_series,
    get_trends_by_series,
    get_seasonality_by_series,
    agg_moving_average,
    agg_rate_of_change,
    agg_anomaly_detection,
    agg_pattern_frequency,
    agg_trend_summary,
    agg_series_count_by_frequency,
    agg_series_count_by_patient,
    agg_anomaly_count_by_series,
    agg_avg_vitals_by_patient,
    agg_prediction_trend,
)

# ─── ER diagram path ─────────────────────────────────────────────────────────
ER_DIAGRAM_PATH = os.path.join(os.path.dirname(__file__), "er_diagram.png")


def render_m30_page():
    """Main entry point — called from patient_dashboard when view == 'm30'."""

    st.markdown("# 📊 E6 — Time-Series Patient Health Data System")
    st.markdown("*Temporal data analysis · Pattern recognition · Trend detection · Prognosis prediction*")
    st.divider()

    tab_home, tab_er, tab_collections, tab_queries, tab_analytics, tab_predictions = st.tabs(
        ["🏠 Home", "🔗 ER Diagram", "📋 Collections", "🔍 Queries", "📊 Analytics", "🔮 Predictions"]
    )

    with tab_home:
        _render_home_tab()
    with tab_er:
        _render_er_tab()
    with tab_collections:
        _render_collections_tab()
    with tab_queries:
        _render_queries_tab()
    with tab_analytics:
        _render_analytics_tab()
    with tab_predictions:
        _render_predictions_tab()

    st.divider()
    if st.button("⬅ Back to ICU & Real-Time Monitoring"):
        st.session_state.view = "category"
        st.rerun()


# ──────────────────────────────────────────────────────────────────────────────
#  TAB 1 — HOME
# ──────────────────────────────────────────────────────────────────────────────

def _render_home_tab():
    stats = get_collection_stats()

    st.markdown("### 📈 Database Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("⏱️ Time Series", f"{stats['time_series']:,}")
    c2.metric("🔍 Patterns", stats["patterns"])
    c3.metric("📈 Trends", stats["trends"])
    c4.metric("🔄 Seasonality", stats["seasonality"])

    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 📊 Entities")
        st.info(
            "**TimeSeries** — Patient vital sign recordings: HeartRate, SystolicBP, "
            "DiastolicBP, Temperature. Each record is a single timestamp reading."
        )
        st.info(
            "**Pattern** — Detected patterns (Spikes, Dips, etc.) "
            "with timestamps, metrics, and significance scores."
        )
    with col2:
        st.markdown("### 📊 Entities (cont.)")
        st.info(
            "**Trend** — Directional trends (Increasing/Decreasing/Stable) per metric "
            "with slope values showing rate of change."
        )
        st.info(
            "**Seasonality** — Cyclical patterns (Daily, Weekly, etc.) "
            "observed per metric with max amplitude."
        )

    st.divider()

    st.markdown("### 🔗 Relationships")
    st.markdown("""
| Relationship | From | To | Cardinality |
|---|---|---|---|
| **Exhibits** | TimeSeries | Trend | 1 : N |
| **Identifies** | TimeSeries | Pattern | 1 : N |
| **Follows** | TimeSeries | Seasonality | 1 : 1 |
    """)

    st.divider()
    st.markdown("### ⚙️ Technical Specifications")
    t1, t2 = st.columns(2)
    with t1:
        st.markdown("""
        - **Metrics:** HeartRate, SystolicBP, DiastolicBP, Temperature
        - **Analysis:** Moving averages, Rate of change, Cyclical patterns
        """)
    with t2:
        st.markdown("""
        - **Advanced:** Anomaly detection, Predictive modeling
        - **Database:** MongoDB Atlas (document-oriented)
        """)


# ──────────────────────────────────────────────────────────────────────────────
#  TAB 2 — ER DIAGRAM
# ──────────────────────────────────────────────────────────────────────────────

def _render_er_tab():
    st.markdown("### 🔗 Entity-Relationship Diagram")
    if os.path.exists(ER_DIAGRAM_PATH):
        st.image(ER_DIAGRAM_PATH, caption="ER Diagram for Time-Series Patient Health Data System", use_container_width=True)
    else:
        st.warning("ER diagram image not found at `src/modules/m30/er_diagram.png`")


# ──────────────────────────────────────────────────────────────────────────────
#  TAB 3 — COLLECTIONS
# ──────────────────────────────────────────────────────────────────────────────

def _render_collections_tab():
    st.markdown("### 📋 Browse MongoDB Collections")

    collection_choice = st.selectbox(
        "Select collection",
        ["time_series", "patterns", "trends", "seasonality"],
        key="m30_col_choice",
    )

    if collection_choice == "time_series":
        series_ids = get_distinct_series_ids()
        if not series_ids:
            st.warning("No time-series data found.")
            return

        selected_sid = st.selectbox("Filter by Series_ID:", series_ids, key="m30_ts_sid")
        data = get_time_series_by_series_id(selected_sid, limit=200)
        if data:
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True)
            st.caption(f"Showing {len(data)} records for **{selected_sid}**")

            # Chart
            if "Timestamp" in df.columns:
                st.markdown("#### 📈 Vitals Over Time")
                chart_cols = [c for c in METRICS if c in df.columns]
                if chart_cols:
                    chart_df = df[["Timestamp"] + chart_cols].copy()
                    chart_df = chart_df.set_index("Timestamp")
                    st.line_chart(chart_df)
        else:
            st.info("No data for this Series_ID.")

    elif collection_choice == "patterns":
        data = get_all_patterns()
        if data:
            st.dataframe(pd.DataFrame(data), use_container_width=True)
            st.caption(f"Showing {len(data)} pattern records")
        else:
            st.warning("No pattern data found.")

    elif collection_choice == "trends":
        data = get_all_trends()
        if data:
            st.dataframe(pd.DataFrame(data), use_container_width=True)
            st.caption(f"Showing {len(data)} trend records")
        else:
            st.warning("No trend data found.")

    elif collection_choice == "seasonality":
        data = get_all_seasonality()
        if data:
            st.dataframe(pd.DataFrame(data), use_container_width=True)
            st.caption(f"Showing {len(data)} seasonality records")
        else:
            st.warning("No seasonality data found.")


# ──────────────────────────────────────────────────────────────────────────────
#  TAB 4 — QUERIES
# ──────────────────────────────────────────────────────────────────────────────

def _render_queries_tab():
    st.markdown("### 🔍 MongoDB Aggregation Pipelines")

    query_choice = st.selectbox(
        "Select a query to run",
        [
            "Pattern frequency analysis",
            "Trend direction summary",
            "Records per Frequency type",
            "Records per Patient",
            "Anomaly count by Series",
            "Average vitals by Patient",
            "Moving average (select series)",
            "Rate of change (select series)",
            "Anomaly detection (select series)",
        ],
        key="m30_query_choice",
    )

    if query_choice == "Pattern frequency analysis":
        st.code("""
db.patterns.aggregate([
  { $group: {
      _id: "$Pattern_Type",
      count: { $sum: 1 },
      avg_significance: { $avg: "$Significance_Score" }
  }},
  { $sort: { count: -1 } }
])""", language="javascript")
        if st.button("▶️ Execute", key="exec_pat_freq"):
            results = agg_pattern_frequency()
            if results:
                df = pd.DataFrame(results)
                df.columns = ["Pattern Type", "Count", "Avg Significance"]
                st.dataframe(df, use_container_width=True)
                st.bar_chart(df.set_index("Pattern Type")["Count"])
            else:
                st.info("No data available.")

    elif query_choice == "Trend direction summary":
        st.code("""
db.trends.aggregate([
  { $group: {
      _id: "$Direction",
      count: { $sum: 1 },
      avg_slope: { $avg: "$Slope_Value" }
  }},
  { $sort: { count: -1 } }
])""", language="javascript")
        if st.button("▶️ Execute", key="exec_trend_sum"):
            results = agg_trend_summary()
            if results:
                df = pd.DataFrame(results)
                df.columns = ["Direction", "Count", "Avg Slope"]
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No data available.")

    elif query_choice == "Records per Frequency type":
        st.code("""
db.time_series.aggregate([
  { $group: { _id: "$Frequency", count: { $sum: 1 } } },
  { $sort: { count: -1 } }
])""", language="javascript")
        if st.button("▶️ Execute", key="exec_freq"):
            results = agg_series_count_by_frequency()
            if results:
                df = pd.DataFrame(results)
                df.columns = ["Frequency", "Count"]
                st.dataframe(df, use_container_width=True)
                st.bar_chart(df.set_index("Frequency")["Count"])
            else:
                st.info("No data available.")

    elif query_choice == "Records per Patient":
        st.code("""
db.time_series.aggregate([
  { $group: { _id: "$Patient_ID", count: { $sum: 1 } } },
  { $sort: { count: -1 } }
])""", language="javascript")
        if st.button("▶️ Execute", key="exec_patient"):
            results = agg_series_count_by_patient()
            if results:
                df = pd.DataFrame(results)
                df.columns = ["Patient ID", "Count"]
                st.dataframe(df, use_container_width=True)
                st.bar_chart(df.set_index("Patient ID")["Count"])
            else:
                st.info("No data available.")

    elif query_choice == "Anomaly count by Series":
        st.code("""
db.time_series.aggregate([
  { $match: { IsAnomaly: true } },
  { $group: { _id: "$Series_ID", anomaly_count: { $sum: 1 } } },
  { $sort: { anomaly_count: -1 } }
])""", language="javascript")
        if st.button("▶️ Execute", key="exec_anomaly_count"):
            results = agg_anomaly_count_by_series()
            if results:
                df = pd.DataFrame(results)
                df.columns = ["Series ID", "Anomaly Count"]
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No anomalies found in the data.")

    elif query_choice == "Average vitals by Patient":
        st.code("""
db.time_series.aggregate([
  { $match: { Patient_ID: "<selected>" } },
  { $group: {
      _id: "$Patient_ID",
      avg_heart_rate: { $avg: "$HeartRate" },
      avg_systolic: { $avg: "$SystolicBP" },
      avg_diastolic: { $avg: "$DiastolicBP" },
      avg_temp: { $avg: "$Temperature" },
      total_records: { $sum: 1 },
      anomaly_count: { $sum: { $cond: ["$IsAnomaly", 1, 0] } }
  }}
])""", language="javascript")
        patient_ids = get_distinct_patient_ids()
        if patient_ids:
            pid = st.selectbox("Select Patient", patient_ids, key="m30_avg_patient")
            if st.button("▶️ Execute", key="exec_avg_vitals"):
                result = agg_avg_vitals_by_patient(pid)
                if result:
                    mc1, mc2, mc3, mc4 = st.columns(4)
                    mc1.metric("❤️ Avg HR", f"{result['avg_heart_rate']:.1f}")
                    mc2.metric("🩸 Avg SysBP", f"{result['avg_systolic']:.1f}")
                    mc3.metric("🩸 Avg DiaBP", f"{result['avg_diastolic']:.1f}")
                    mc4.metric("🌡️ Avg Temp", f"{result['avg_temp']:.1f}")
                    st.info(f"Total records: **{result['total_records']}** | Anomalies: **{result['anomaly_count']}**")
                else:
                    st.info("No data for this patient.")

    elif query_choice in ("Moving average (select series)", "Rate of change (select series)", "Anomaly detection (select series)"):
        series_ids = get_distinct_series_ids()
        if not series_ids:
            st.warning("No time-series data. Check the database.")
            return
        selected_sid = st.selectbox("Select Series_ID", series_ids, key="m30_query_series")
        metric = st.selectbox("Select Metric", METRICS, key="m30_query_metric")

        if "Moving average" in query_choice:
            window = st.slider("Window size", 3, 20, 5, key="m30_ma_window")
            st.code(f"""# Moving Average — window={window}
# Metric: {metric}, Series: '{selected_sid}'""", language="python")
            if st.button("▶️ Execute", key="exec_ma"):
                results = agg_moving_average(selected_sid, metric, window)
                if results:
                    df = pd.DataFrame(results)
                    st.line_chart(df.set_index("Timestamp")[["Value", "Moving_Avg"]])
                    with st.expander("Raw results"):
                        st.dataframe(df, use_container_width=True)
                else:
                    st.info("No data points available.")

        elif "Rate of change" in query_choice:
            st.code(f"""# Rate of Change
# Metric: {metric}, Series: '{selected_sid}'""", language="python")
            if st.button("▶️ Execute", key="exec_roc"):
                results = agg_rate_of_change(selected_sid, metric)
                if results:
                    df = pd.DataFrame(results)
                    st.line_chart(df.set_index("Timestamp")["Pct_Change"])
                    with st.expander("Raw results"):
                        st.dataframe(df, use_container_width=True)
                else:
                    st.info("No data points available.")

        elif "Anomaly detection" in query_choice:
            sigma = st.slider("Sigma threshold", 1.0, 3.0, 2.0, 0.5, key="m30_sigma")
            st.code(f"""# Anomaly Detection — {metric}
# Flagging values outside mean ± {sigma}σ""", language="python")
            if st.button("▶️ Execute", key="exec_anomaly"):
                results, mean, std = agg_anomaly_detection(selected_sid, metric, sigma)
                if results:
                    st.info(f"Mean: **{mean}** | Std Dev: **{std}** | Bounds: [{round(mean - sigma*std, 2)}, {round(mean + sigma*std, 2)}]")
                    df = pd.DataFrame(results)
                    anomaly_count = df["Is_Anomaly"].sum()
                    st.metric("🚨 Anomalies Detected", int(anomaly_count))
                    chart_df = df[["Timestamp", "Value", "Upper_Bound", "Lower_Bound"]].set_index("Timestamp")
                    st.line_chart(chart_df)
                    with st.expander("Anomaly details"):
                        anom = df[df["Is_Anomaly"]]
                        if not anom.empty:
                            st.dataframe(anom[["Timestamp", "Value"]], use_container_width=True)
                        else:
                            st.success("No anomalies detected with current threshold.")
                else:
                    st.info("No data points available.")


# ──────────────────────────────────────────────────────────────────────────────
#  TAB 5 — ANALYTICS
# ──────────────────────────────────────────────────────────────────────────────

def _render_analytics_tab():
    st.markdown("### 📊 Time-Series Analytics Dashboard")

    series_ids = get_distinct_series_ids()
    if not series_ids:
        st.warning("No time-series data available.")
        return

    selected_sid = st.selectbox("Select Series_ID for analysis", series_ids, key="m30_analytics_series")
    metric = st.selectbox("Select Metric", METRICS, key="m30_analytics_metric")

    # Basic info
    data = get_time_series_by_series_id(selected_sid, limit=5)
    if data:
        d = data[0]
        st.markdown(f"**Patient:** {d.get('Patient_ID', 'N/A')} | **Frequency:** {d.get('Frequency', 'N/A')} | **Metric:** {metric}")
    st.divider()

    # Three-column analysis
    col_ma, col_trend, col_pattern = st.columns(3)

    with col_ma:
        st.markdown("#### 📉 Moving Average")
        ma_data = agg_moving_average(selected_sid, metric, 5)
        if ma_data:
            df = pd.DataFrame(ma_data)
            st.line_chart(df.set_index("Timestamp")[["Value", "Moving_Avg"]])
        else:
            st.caption("No data")

    with col_trend:
        st.markdown("#### 📈 Trends")
        trends = get_trends_by_series(selected_sid)
        if trends:
            for t in trends:
                icon = {"Increasing": "🔼", "Decreasing": "🔽", "Stable": "➡️"}.get(t.get("Direction", ""), "•")
                st.markdown(f"{icon} **{t.get('Metric', '?')}** — {t.get('Direction', '?')} (slope: `{t.get('Slope_Value', 0):.4f}`)")
        else:
            st.caption("No trends detected")

    with col_pattern:
        st.markdown("#### 🔍 Patterns")
        patterns = get_patterns_by_series(selected_sid)
        if patterns:
            for p in patterns[:10]:  # limit display
                st.markdown(f"• **{p.get('Pattern_Type', '?')}** ({p.get('Metric', '?')}) — score: `{p.get('Significance_Score', 0):.2f}`")
            if len(patterns) > 10:
                st.caption(f"...and {len(patterns) - 10} more")
        else:
            st.caption("No patterns detected")

    st.divider()

    # Rate of change
    st.markdown("#### ⚡ Rate of Change")
    roc_data = agg_rate_of_change(selected_sid, metric)
    if roc_data:
        df_roc = pd.DataFrame(roc_data)
        st.line_chart(df_roc.set_index("Timestamp")["Pct_Change"])
    else:
        st.caption("Not enough data points")

    st.divider()

    # Seasonality
    st.markdown("#### 🔄 Seasonality")
    seasonality = get_seasonality_by_series(selected_sid)
    if seasonality:
        for s in seasonality:
            st.info(f"🔄 **{s.get('Metric', '?')}** — Cycle: **{s.get('Cycle_Period', '?')}** | Amplitude: `{s.get('Max_Amplitude', 0):.2f}`")
    else:
        st.caption("No seasonality data for this series")


# ──────────────────────────────────────────────────────────────────────────────
#  TAB 6 — PREDICTIONS
# ──────────────────────────────────────────────────────────────────────────────

def _render_predictions_tab():
    st.markdown("### 🔮 Prognosis Prediction & Anomaly Analysis")

    series_ids = get_distinct_series_ids()
    if not series_ids:
        st.warning("No time-series data available.")
        return

    selected_sid = st.selectbox("Select Series_ID for prediction", series_ids, key="m30_pred_series")
    metric = st.selectbox("Select Metric", METRICS, key="m30_pred_metric")

    col_cfg1, col_cfg2 = st.columns(2)
    with col_cfg1:
        forecast_steps = st.slider("Forecast steps", 5, 30, 10, key="m30_forecast_steps")
    with col_cfg2:
        sigma = st.slider("Anomaly sigma", 1.0, 3.0, 2.0, 0.5, key="m30_pred_sigma")

    st.divider()

    # Prediction chart
    st.markdown(f"#### 📈 {metric} Forecast (Linear Regression)")
    actual_points, predicted_points = agg_prediction_trend(selected_sid, metric, forecast_steps)

    if actual_points:
        actual_df = pd.DataFrame([{"Timestamp": p["Timestamp"], "Actual": p["Value"]} for p in actual_points])

        if predicted_points:
            pred_df = pd.DataFrame([{"Timestamp": p["Timestamp"], "Predicted": p["Value"]} for p in predicted_points])
            # Bridge for continuity
            bridge = pd.DataFrame([{"Timestamp": actual_points[-1]["Timestamp"], "Predicted": actual_points[-1]["Value"]}])
            pred_df = pd.concat([bridge, pred_df], ignore_index=True)
            merged = pd.merge(actual_df, pred_df, on="Timestamp", how="outer").sort_values("Timestamp").set_index("Timestamp")
            st.line_chart(merged)
            st.success(f"📊 Generated {len(predicted_points)} predicted points from {len(actual_points)} historical points.")
        else:
            st.line_chart(actual_df.set_index("Timestamp")["Actual"])
            st.info("Not enough data for prediction.")
    else:
        st.warning("No data points for this series.")

    st.divider()

    # Anomaly detection
    st.markdown(f"#### 🚨 {metric} Anomaly Detection Summary")
    anomalies, mean_val, std_val = agg_anomaly_detection(selected_sid, metric, sigma)
    if anomalies:
        df_anom = pd.DataFrame(anomalies)
        anomaly_count = int(df_anom["Is_Anomaly"].sum())
        total = len(df_anom)

        ac1, ac2, ac3, ac4 = st.columns(4)
        ac1.metric("Total Points", total)
        ac2.metric("Mean", mean_val)
        ac3.metric("Std Dev", std_val)
        ac4.metric("🚨 Anomalies", anomaly_count)

        if anomaly_count > 0:
            st.warning(f"⚠️ {anomaly_count} anomalous readings ({round(anomaly_count/total*100, 1)}% of data points)")
            anom_rows = df_anom[df_anom["Is_Anomaly"]]
            st.dataframe(anom_rows[["Timestamp", "Value", "Lower_Bound", "Upper_Bound"]], use_container_width=True)
        else:
            st.success("✅ No anomalies detected — all values within normal range.")
    else:
        st.info("No data available for anomaly analysis.")

    st.divider()

    # Clinical interpretation
    st.markdown("#### 🏥 Clinical Interpretation")
    trends = get_trends_by_series(selected_sid)
    patterns = get_patterns_by_series(selected_sid)

    if trends:
        for t in trends:
            m = t.get("Metric", "Unknown")
            direction = t.get("Direction", "Unknown")
            slope = t.get("Slope_Value", 0)
            if direction == "Increasing" and slope > 0.5:
                st.warning(f"⬆️ **{m}** significant increasing trend (slope: {slope:.4f}). Monitor closely.")
            elif direction == "Decreasing" and slope < -0.5:
                st.warning(f"⬇️ **{m}** significant decreasing trend (slope: {slope:.4f}). Investigate cause.")
            else:
                icon = {"Increasing": "⬆️", "Decreasing": "⬇️", "Stable": "➡️"}.get(direction, "•")
                st.info(f"{icon} **{m}** — {direction} (slope: {slope:.4f}). Within normal variation.")

    if patterns:
        high_sig = [p for p in patterns if p.get("Significance_Score", 0) > 3.0]
        if high_sig:
            for p in high_sig[:5]:
                st.error(f"🔴 High-significance pattern: **{p.get('Pattern_Type', '?')}** on {p.get('Metric', '?')} (score: {p.get('Significance_Score', 0):.2f})")
        else:
            st.success("✅ No high-significance patterns requiring attention.")
