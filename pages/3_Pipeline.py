import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from utils import require_login, require_data, sidebar_nav, color_label, P

st.set_page_config(page_title="Pipeline · Log Classifier", page_icon="🔄", layout="wide")
require_login(); require_data(); sidebar_nav("Pipeline")

df = st.session_state["result_df"]

st.markdown(f"<h2 style='color:{P['primary']}'>🔄 Preprocessing Pipeline</h2>", unsafe_allow_html=True)
st.markdown("Full transformation trace: **Raw Log → Cleaned Message → Classified Label**.")

e1, e2, e3 = st.columns(3)
e1.info("**① Raw Log**\nTimestamps, log levels, PIDs, host names and stack traces — as emitted by the system.")
e2.info("**② Cleaned Message**\nAll metadata stripped by the regex preprocessor, leaving only semantic content.")
e3.info("**③ Label**\nClassified by Regex → BERT → LLM depending on source and model confidence.")

st.divider()

sources  = sorted(df["source"].str.strip().unique().tolist())
sel_src  = st.multiselect("Filter by source", sources, default=sources)
view     = df[df["source"].str.strip().isin(sel_src)]

if "cleaned_message" in df.columns:
    pdf = view[["source", "log_message", "cleaned_message", "target_label"]].copy()
    pdf.columns = ["Source", "Raw Log", "Cleaned Message", "Label"]
    st.dataframe(pdf.style.applymap(color_label, subset=["Label"]),
                 use_container_width=True, hide_index=True)
    st.caption(f"Showing {len(pdf):,} of {len(df):,} logs")
else:
    st.warning("Cleaned message column not found — please re-run classification from the Upload page.")
