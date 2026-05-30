import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from utils import require_login, require_data, sidebar_nav, color_label, LABEL_COLORS, P
from report_generator import build_report_content, generate_pdf

st.set_page_config(page_title="Summary · Log Classifier", page_icon="📊", layout="wide")
require_login(); require_data(); sidebar_nav("Summary")

df = st.session_state["result_df"]

CRITICAL_LABELS  = {"Workflow Error", "Security Alert", "HTTP Error"}
ERROR_LABELS     = {"Workflow Error", "Security Alert", "HTTP Error"}
CLASSIFIER_MAP   = {
    "Workflow Error": "LLM (Gemini)", "Deprecation Warning": "LLM (Gemini)",
    "User Action": "Regex",           "System Notification": "Regex",
    "Infrastructure Event": "Regex",  "Business Transaction": "Regex",
    "Security Alert": "BERT",         "HTTP Success": "BERT",
    "HTTP Error": "BERT",             "Unclassified": "BERT (low conf)",
}

total        = len(df)
unclassified = int((df["target_label"] == "Unclassified").sum())
error_ct     = int(df["target_label"].isin(ERROR_LABELS).sum())
classified_rate = round((1 - unclassified / total) * 100, 1)
error_rate      = round(error_ct / total * 100, 1)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(f"<h2 style='color:{P['primary']}'>📊 Classification Summary</h2>", unsafe_allow_html=True)
st.caption(f"{total:,} logs · {df['source'].nunique()} sources · {df['target_label'].nunique()} distinct labels")

# ── Top metrics ───────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Logs",       f"{total:,}")
k2.metric("Classified Rate",  f"{classified_rate}%")
k3.metric("Error / Alert Rate", f"{error_rate}%",
          delta=f"{error_ct} logs need attention", delta_color="inverse")
k4.metric("Unclassified",     unclassified,
          delta="low confidence" if unclassified else "none", delta_color="inverse" if unclassified else "normal")

st.divider()

# ── Per-source health cards ───────────────────────────────────────────────────
st.markdown("### Source Health")
sources = sorted(df["source"].str.strip().unique())
cols = st.columns(len(sources))

for col, src in zip(cols, sources):
    grp       = df[df["source"].str.strip() == src]
    n         = len(grp)
    unc       = int((grp["target_label"] == "Unclassified").sum())
    err       = int(grp["target_label"].isin(ERROR_LABELS).sum())
    top_label = grp["target_label"].value_counts().idxmax()
    health_pct = round((1 - unc / n) * 100)

    if err / n > 0.3:
        border = "#c0392b"
    elif unc / n > 0.2:
        border = "#e67e22"
    else:
        border = "#27ae60"

    col.markdown(
        f"""<div style='background:{P['white']};border:2px solid {border};
        border-radius:12px;padding:14px 16px;'>
        <div style='font-weight:700;font-size:.9rem;color:{P['primary']};
        margin-bottom:10px;'>{src}</div>
        <div style='font-size:.82rem;color:{P['text']};line-height:1.8;'>
        <b>Logs:</b> {n:,}<br>
        <b>Classified:</b> {health_pct}%<br>
        <b>Errors/Alerts:</b> {err} ({round(err/n*100)}%)<br>
        <b>Top label:</b> {top_label}
        </div></div>""",
        unsafe_allow_html=True,
    )

st.divider()

# ── Critical alerts spotlight ─────────────────────────────────────────────────
crit_df = df[df["target_label"].isin(CRITICAL_LABELS)]

if crit_df.empty:
    st.success("No critical logs (Workflow Errors, Security Alerts, or HTTP Errors) found.")
else:
    st.markdown("### Critical Log Spotlight")
    st.caption(f"{len(crit_df)} critical logs across {crit_df['source'].nunique()} source(s) — showing up to 5 per label")

    for label in sorted(CRITICAL_LABELS):
        subset = crit_df[crit_df["target_label"] == label]
        if subset.empty:
            continue
        lc = LABEL_COLORS.get(label, P["muted"])
        st.markdown(
            f"<span style='background:{lc};color:#fff;padding:3px 12px;border-radius:5px;"
            f"font-size:.8rem;font-weight:700;'>{label} — {len(subset)} logs</span>",
            unsafe_allow_html=True,
        )
        sample = subset[["source", "log_message"]].head(5).copy()
        sample.columns = ["Source", "Log Message"]
        st.dataframe(sample, use_container_width=True, hide_index=True)

st.divider()

# ── Label breakdown table ─────────────────────────────────────────────────────
st.markdown("### Label Breakdown")
label_counts = df["target_label"].value_counts()
sdf = label_counts.reset_index()
sdf.columns = ["Label", "Count"]
sdf["Share %"]    = (sdf["Count"] / total * 100).round(1)
sdf["Classifier"] = sdf["Label"].map(CLASSIFIER_MAP).fillna("BERT")
st.dataframe(sdf, use_container_width=True, hide_index=True)

st.divider()

# ── Incident Report Generator ─────────────────────────────────────────────────
st.markdown("### Incident Report")
st.caption(
    "Generates a formal, multi-section PDF report — executive summary, root cause hypotheses, "
    "recommended actions, and more — powered by Groq (Llama 3.3 70B)."
)

col_btn, col_info = st.columns([1, 3])

with col_btn:
    generate_clicked = st.button(
        "Generate Report",
        type="primary",
        use_container_width=True,
        help="Calls Groq to analyse the logs and builds a professional PDF (~10-15 seconds)",
    )

with col_info:
    st.markdown(
        f"<div style='padding:6px 0;font-size:.85rem;color:{P['muted']};'>"
        "Sections: Executive Summary · Severity · User Impact · Affected Systems · "
        "Timeline · Root Cause · Actions · Prevention · Label & Source tables"
        "</div>",
        unsafe_allow_html=True,
    )

if generate_clicked:
    with st.spinner("Analysing logs with Groq and building PDF…"):
        try:
            report_content = build_report_content(df)
            pdf_bytes      = generate_pdf(df, report_content)
            st.session_state["_incident_report_pdf"]     = pdf_bytes
            st.session_state["_incident_report_content"] = report_content
            st.success("Report ready — click below to download.")
        except Exception as e:
            st.error(f"Report generation failed: {e}")

if "_incident_report_pdf" in st.session_state:
    from datetime import datetime
    fname = f"incident_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    st.download_button(
        label="⬇  Download PDF Report",
        data=st.session_state["_incident_report_pdf"],
        file_name=fname,
        mime="application/pdf",
        use_container_width=False,
    )
    # Show quick preview of LLM content
    rc = st.session_state.get("_incident_report_content", {})
    risk      = rc.get("overall_risk_level", "")
    sev_label = rc.get("incident_severity_label", "")
    summary   = rc.get("executive_summary", "")
    if summary:
        risk_col = {"Critical": "#c0392b", "High": "#c0392b", "Medium": "#e67e22",
                    "Low": "#27ae60"}.get(risk, P["muted"])
        st.markdown(
            f"<div style='background:{P['cream']};border:1.5px solid {P['border']};"
            f"border-radius:10px;padding:14px 18px;margin-top:8px;'>"
            f"<span style='background:{risk_col};color:#fff;font-size:.8rem;"
            f"font-weight:700;padding:3px 10px;border-radius:4px;'>{sev_label} · {risk} Risk</span>"
            f"<div style='margin-top:10px;font-size:.88rem;color:{P['text']};line-height:1.65;'>"
            f"{summary}</div></div>",
            unsafe_allow_html=True,
        )
