import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
from utils import require_login, require_data, sidebar_nav, LABEL_COLORS, P

load_dotenv()
_GROQ_KEY = os.environ.get("GROQ_API_KEY")

st.set_page_config(page_title="Dev Insights · Log Classifier", page_icon="🛠️", layout="wide")
require_login(); require_data(); sidebar_nav("Dev Insights")

df = st.session_state["result_df"]

SEVERITY_COLOR = {
    "Critical":  "#c0392b",
    "High":      "#e67e22",
    "Medium":    "#f1c40f",
    "Low":       "#27ae60",
}

ERROR_LABELS = {"Workflow Error", "HTTP Error", "Security Alert"}

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(f"<h2 style='color:{P['primary']}'>🛠️ Developer Insights</h2>", unsafe_allow_html=True)
st.markdown(
    "LLM-powered analysis of your classified logs — understand what users are experiencing "
    "without waiting on QA or product teams."
)
st.divider()

# ── Quick Stats ───────────────────────────────────────────────────────────────
total      = len(df)
error_ct   = int(df["target_label"].isin(ERROR_LABELS).sum())
error_rate = round(error_ct / total * 100, 1)
top_source = df["source"].str.strip().value_counts().idxmax()
top_label  = df["target_label"].value_counts().idxmax()

q1, q2, q3, q4 = st.columns(4)
q1.metric("Total Logs",   total)
q2.metric("Error Rate",   f"{error_rate}%", delta=f"{error_ct} error logs", delta_color="inverse")
q3.metric("Noisiest Source", top_source)
q4.metric("Top Label",    top_label)

st.divider()

# ── Filters ───────────────────────────────────────────────────────────────────
st.markdown("#### Scope the Analysis")
col_src, col_lbl = st.columns(2)

all_sources = sorted(df["source"].str.strip().unique().tolist())
all_labels  = sorted(df["target_label"].unique().tolist())

with col_src:
    sel_sources = st.multiselect("Filter by source", all_sources, default=all_sources,
                                  help="Focus insights on specific systems")
with col_lbl:
    sel_labels = st.multiselect("Filter by label", all_labels, default=all_labels,
                                 help="Focus insights on specific log categories")

scope_df = df[
    df["source"].str.strip().isin(sel_sources) &
    df["target_label"].isin(sel_labels)
].copy()

if scope_df.empty:
    st.warning("No logs match the current filters.")
    st.stop()

st.caption(f"Analysing **{len(scope_df):,}** of {total:,} logs across "
           f"**{scope_df['source'].nunique()}** source(s).")

# ── Distribution mini-chart ───────────────────────────────────────────────────
with st.expander("Log distribution in current scope", expanded=False):
    dist = scope_df["target_label"].value_counts().reset_index()
    dist.columns = ["Label", "Count"]
    fig = px.bar(dist, x="Count", y="Label", orientation="h",
                 color="Label", color_discrete_map=LABEL_COLORS,
                 labels={"Label": "", "Count": "Logs"})
    fig.update_layout(showlegend=False, margin=dict(t=10, b=10),
                      yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Build LLM prompt ──────────────────────────────────────────────────────────
def _build_prompt(frame: pd.DataFrame) -> str:
    label_dist = frame["target_label"].value_counts().to_dict()
    source_dist = frame["source"].str.strip().value_counts().to_dict()

    # Up to 4 sample logs per label so the prompt stays concise
    samples: dict[str, list[str]] = {}
    for label, grp in frame.groupby("target_label"):
        msgs = grp["log_message"].dropna().astype(str).tolist()
        samples[label] = msgs[:4]

    prompt = f"""You are a senior software engineer reviewing production log data to help developers understand what end-users are experiencing.

## Log Statistics
- Total logs in scope: {len(frame)}
- Label distribution: {json.dumps(label_dist, indent=2)}
- Source distribution: {json.dumps(source_dist, indent=2)}

## Sample Logs per Label
{chr(10).join(f'### {lbl}{chr(10)}' + chr(10).join(f'- {m}' for m in msgs) for lbl, msgs in samples.items())}

## Your Task
Analyse the logs above and return a structured JSON object with exactly these keys:

{{
  "severity": "<Critical | High | Medium | Low>",
  "user_impact_summary": "<2–3 sentences: what are real users likely experiencing right now?>",
  "top_issues": [
    {{"title": "...", "affected_label": "...", "affected_source": "...", "description": "...", "user_facing_symptom": "..."}}
  ],
  "root_cause_hypotheses": [
    {{
      "issue": "<short title for the problem>",
      "likely_cause": "<detailed technical explanation of what is probably causing this — be specific about the system, component, or code path>",
      "evidence": "<which log patterns or messages from the data support this hypothesis>",
      "affected_components": "<list the specific services, modules, or infrastructure layers involved>",
      "investigation_steps": "<step-by-step: what a developer should check first, second, third to confirm or rule this out>",
      "confidence": "<High | Medium | Low>"
    }}
  ],
  "recommended_actions": [
    {{
      "priority": "<P0 | P1 | P2>",
      "action": "<clear, specific action title>",
      "rationale": "<why this action is needed and what risk it addresses>",
      "steps": "<concrete numbered steps the developer should follow to implement this fix or investigation>",
      "estimated_effort": "<e.g. 30 min, 2 hours, 1 day>",
      "expected_outcome": "<what should be different in the logs or system behaviour after this action is completed>"
    }}
  ],
  "positive_signals": "<Any good news from the logs — e.g. high HTTP success rate, no security alerts, etc.>"
}}

Return ONLY the JSON — no prose before or after it.
"""
    return prompt


def _call_llm(prompt: str) -> dict:
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {_GROQ_KEY}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 4096,
        },
        timeout=60,
    )
    resp.raise_for_status()
    raw = resp.json()["choices"][0]["message"]["content"].strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


# ── Generate button ───────────────────────────────────────────────────────────
scope_key = f"insights_{hash(tuple(sorted(sel_sources)) + tuple(sorted(sel_labels)) + (len(scope_df),))}"

if st.button("🔍  Generate Developer Insights", type="primary", use_container_width=True):
    with st.spinner("Asking LLM to analyse your logs…"):
        try:
            result = _call_llm(_build_prompt(scope_df))
            st.session_state[scope_key] = result
        except json.JSONDecodeError as e:
            st.error(f"LLM returned malformed JSON: {e}")
            st.stop()
        except Exception as e:
            st.error(f"LLM call failed: {e}")
            st.stop()

insights = st.session_state.get(scope_key)
if not insights:
    st.info("Click **Generate Developer Insights** above to run the analysis.")
    st.stop()

# ── Render insights ───────────────────────────────────────────────────────────
sev       = insights.get("severity", "Medium")
sev_color = SEVERITY_COLOR.get(sev, "#95a5a6")

st.markdown(
    f"<div style='background:{sev_color};color:#fff;padding:10px 18px;border-radius:10px;"
    f"font-size:1.05rem;font-weight:700;display:inline-block;margin-bottom:12px;'>"
    f"Overall Severity: {sev}</div>",
    unsafe_allow_html=True,
)

# User impact
st.markdown("### 👥 User Impact")
st.info(insights.get("user_impact_summary", "—"))

# Positive signals
pos = insights.get("positive_signals", "")
if pos:
    st.success(f"**Good news:** {pos}")

st.divider()

# Top issues
top_issues = insights.get("top_issues", [])
if top_issues:
    st.markdown("### 🔥 Top Issues")
    cols = st.columns(min(len(top_issues), 3))
    for i, issue in enumerate(top_issues):
        with cols[i % 3]:
            st.markdown(
                f"""<div style='background:{P['white']};border:1.5px solid {P['border']};
                border-radius:12px;padding:16px 18px;margin-bottom:12px;'>
                <div style='font-weight:700;color:{P['primary']};font-size:.95rem;margin-bottom:6px;'>
                {issue.get('title','')}</div>
                <div style='font-size:.78rem;color:{P['muted']};margin-bottom:8px;'>
                {issue.get('affected_source','')} · {issue.get('affected_label','')}</div>
                <div style='font-size:.85rem;color:{P['text']};margin-bottom:8px;'>
                {issue.get('description','')}</div>
                <div style='background:{P['softblush']};border-radius:6px;padding:6px 10px;
                font-size:.82rem;color:{P['text']};'>
                <b>User sees:</b> {issue.get('user_facing_symptom','')}</div>
                </div>""",
                unsafe_allow_html=True,
            )

st.divider()

# Root cause hypotheses
hypotheses = insights.get("root_cause_hypotheses", [])
if hypotheses:
    st.markdown("### 🔬 Root Cause Hypotheses")
    conf_color = {"High": "#27ae60", "Medium": "#e67e22", "Low": "#95a5a6"}
    for h in hypotheses:
        conf  = h.get("confidence", "Medium")
        color = conf_color.get(conf, "#95a5a6")
        with st.expander(f"**{h.get('issue', '')}**  —  Confidence: {conf}", expanded=True):
            badge = (f"<span style='background:{color};color:#fff;border-radius:5px;"
                     f"padding:2px 10px;font-size:.76rem;font-weight:700;'>{conf} Confidence</span>")
            st.markdown(badge, unsafe_allow_html=True)

            st.markdown("**Likely Cause**")
            st.markdown(h.get("likely_cause", "—"))

            evidence = h.get("evidence", "")
            if evidence:
                st.markdown("**Supporting Evidence from Logs**")
                st.info(evidence)

            components = h.get("affected_components", "")
            if components:
                st.markdown("**Affected Components**")
                st.markdown(components)

            steps = h.get("investigation_steps", "")
            if steps:
                st.markdown("**How to Investigate**")
                st.code(steps, language=None)

st.divider()

# Recommended actions
actions = insights.get("recommended_actions", [])
if actions:
    st.markdown("### ✅ Recommended Actions")
    priority_color = {"P0": "#c0392b", "P1": "#e67e22", "P2": "#2980b9"}
    for act in actions:
        pri   = act.get("priority", "P2")
        color = priority_color.get(pri, "#7f8c8d")
        with st.expander(
            f"**[{pri}]** {act.get('action', '')}  —  ⏱ {act.get('estimated_effort', '')}",
            expanded=True,
        ):
            badge = (f"<span style='background:{color};color:#fff;border-radius:5px;"
                     f"padding:2px 10px;font-size:.76rem;font-weight:800;'>{pri}</span>")
            st.markdown(badge, unsafe_allow_html=True)

            st.markdown("**Why this matters**")
            st.markdown(act.get("rationale", "—"))

            steps = act.get("steps", "")
            if steps:
                st.markdown("**Steps to implement**")
                st.code(steps, language=None)

            outcome = act.get("expected_outcome", "")
            if outcome:
                st.markdown("**Expected outcome**")
                st.success(outcome)

st.divider()

# Sample logs drill-down
with st.expander("🔎 Drill down — sample logs by label", expanded=False):
    for label, grp in scope_df.groupby("target_label"):
        st.markdown(f"**{label}** ({len(grp)} logs)")
        sample = grp[["source", "log_message"]].head(5).copy()
        sample.columns = ["Source", "Log Message"]
        st.dataframe(sample, use_container_width=True, hide_index=True)
