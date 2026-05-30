import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from utils import require_login, require_data, sidebar_nav, LABEL_COLORS, P

st.set_page_config(page_title="Charts · Log Classifier", page_icon="📈", layout="wide")
require_login(); require_data(); sidebar_nav("Charts")

df = st.session_state["result_df"]

SEVERITY_MAP = {
    "Workflow Error":       "Critical",
    "Security Alert":       "Critical",
    "HTTP Error":           "Warning",
    "Deprecation Warning":  "Warning",
    "Unclassified":         "Unknown",
    "HTTP Success":         "Healthy",
    "User Action":          "Healthy",
    "System Notification":  "Healthy",
    "Infrastructure Event": "Healthy",
    "Business Transaction": "Healthy",
}
SEVERITY_COLOR = {
    "Critical": "#c0392b",
    "Warning":  "#e67e22",
    "Unknown":  "#95a5a6",
    "Healthy":  "#27ae60",
}

st.markdown(f"<h2 style='color:{P['primary']}'>📈 Analytical Charts</h2>", unsafe_allow_html=True)
st.caption("Cross-source patterns, severity trends, and error deep-dives.")

df["severity"] = df["target_label"].map(SEVERITY_MAP).fillna("Unknown")
sources = sorted(df["source"].str.strip().unique())

# ── 1. Heatmap: source × label ────────────────────────────────────────────────
st.markdown("### Log Density Heatmap — Source × Label")
st.caption("Colour intensity = number of logs. Reveals which source dominates each label.")

pivot = df.groupby(["source", "target_label"]).size().reset_index(name="count")
heat  = pivot.pivot(index="source", columns="target_label", values="count").fillna(0)

fig_heat = go.Figure(go.Heatmap(
    z=heat.values,
    x=heat.columns.tolist(),
    y=heat.index.tolist(),
    colorscale=[[0, P["cream"]], [0.3, P["blush"]], [0.7, P["primary"]], [1, "#4a1020"]],
    text=heat.values.astype(int),
    texttemplate="%{text}",
    hovertemplate="Source: %{y}<br>Label: %{x}<br>Count: %{z}<extra></extra>",
))
fig_heat.update_layout(
    xaxis=dict(tickangle=-20, title=""),
    yaxis=dict(title=""),
    margin=dict(t=20, b=10),
    height=max(200, len(sources) * 60),
)
st.plotly_chart(fig_heat, use_container_width=True)

st.divider()

# ── 2. Error rate by source ───────────────────────────────────────────────────
st.markdown("### Error & Alert Rate by Source")
st.caption("What percentage of each source's logs are Workflow Errors, HTTP Errors, or Security Alerts.")

ERROR_LABELS = {"Workflow Error", "Security Alert", "HTTP Error"}
src_stats = []
for src, grp in df.groupby(df["source"].str.strip()):
    n   = len(grp)
    err = int(grp["target_label"].isin(ERROR_LABELS).sum())
    src_stats.append({"Source": src, "Error Rate %": round(err / n * 100, 1), "Errors": err, "Total": n})

src_stats_df = pd.DataFrame(src_stats).sort_values("Error Rate %", ascending=True)

fig_err = px.bar(
    src_stats_df, x="Error Rate %", y="Source", orientation="h",
    text="Error Rate %",
    color="Error Rate %",
    color_continuous_scale=[[0, "#27ae60"], [0.4, "#e67e22"], [1, "#c0392b"]],
    labels={"Source": "", "Error Rate %": "Error / Alert Rate (%)"},
    custom_data=["Errors", "Total"],
)
fig_err.update_traces(
    texttemplate="%{text}%",
    textposition="outside",
    hovertemplate="<b>%{y}</b><br>Error Rate: %{x}%<br>Errors: %{customdata[0]} / %{customdata[1]}<extra></extra>",
)
fig_err.update_layout(
    coloraxis_showscale=False,
    margin=dict(t=10, b=10),
    xaxis=dict(range=[0, max(src_stats_df["Error Rate %"]) + 10]),
)
st.plotly_chart(fig_err, use_container_width=True)

st.divider()

# ── 3. Severity breakdown per source ─────────────────────────────────────────
st.markdown("### Severity Breakdown per Source")
st.caption("Each source split into Critical / Warning / Unknown / Healthy tiers.")

sev_pivot = (
    df.assign(source=df["source"].str.strip())
      .groupby(["source", "severity"])
      .size()
      .reset_index(name="count")
)
fig_sev = px.bar(
    sev_pivot, x="source", y="count", color="severity",
    barmode="stack",
    color_discrete_map=SEVERITY_COLOR,
    category_orders={"severity": ["Critical", "Warning", "Unknown", "Healthy"]},
    labels={"source": "Source", "count": "Log Count", "severity": "Severity"},
    text_auto=True,
)
fig_sev.update_layout(xaxis_tickangle=-15, margin=dict(t=10, b=10))
st.plotly_chart(fig_sev, use_container_width=True)

st.divider()

# ── 4. Top repeated error messages ───────────────────────────────────────────
st.markdown("### Top Repeated Error Messages")
st.caption("Most frequent individual log messages among Workflow Errors, HTTP Errors, and Security Alerts.")

err_df = df[df["target_label"].isin(ERROR_LABELS)].copy()
if err_df.empty:
    st.success("No error logs found — nothing to show here.")
else:
    col_label, col_src = st.columns(2)
    with col_label:
        sel_label = st.multiselect("Filter by label", sorted(ERROR_LABELS),
                                   default=sorted(ERROR_LABELS))
    with col_src:
        sel_src = st.multiselect("Filter by source", sources, default=sources)

    view = err_df[
        err_df["target_label"].isin(sel_label) &
        err_df["source"].str.strip().isin(sel_src)
    ]

    if view.empty:
        st.info("No logs match the selected filters.")
    else:
        top_msgs = (
            view.groupby(["log_message", "source", "target_label"])
                .size()
                .reset_index(name="Occurrences")
                .sort_values("Occurrences", ascending=False)
                .head(20)
                .rename(columns={"log_message": "Log Message",
                                 "source": "Source",
                                 "target_label": "Label"})
        )
        st.dataframe(top_msgs, use_container_width=True, hide_index=True)
