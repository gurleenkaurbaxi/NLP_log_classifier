import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from utils import require_login, require_data, sidebar_nav, color_label, P

st.set_page_config(page_title="Filter & Export · Log Classifier", page_icon="🔎", layout="wide")
require_login(); require_data(); sidebar_nav("Filter & Export")

df = st.session_state["result_df"]

st.markdown(f"<h2 style='color:{P['primary']}'>🔎 Filter & Export</h2>", unsafe_allow_html=True)
st.caption("Slice results by source or label, inspect individual logs, and download.")

f1, f2 = st.columns(2)
with f1:
    label_opts = sorted([l for l in df["target_label"].unique() if l is not None])
    sel_labels = st.multiselect("Filter by label",  label_opts, default=label_opts)
with f2:
    src_opts   = sorted(df["source"].str.strip().unique().tolist())
    sel_srcs   = st.multiselect("Filter by source", src_opts,   default=src_opts)

filtered = df[
    df["target_label"].isin(sel_labels) &
    df["source"].str.strip().isin(sel_srcs)
].copy()

st.caption(f"Showing **{len(filtered):,}** of **{len(df):,}** logs")

display_cols = (["source","log_message","cleaned_message","target_label"]
                if "cleaned_message" in filtered.columns
                else ["source","log_message","target_label"])

st.dataframe(filtered[display_cols].style.applymap(color_label, subset=["target_label"]),
             use_container_width=True, hide_index=True)

st.divider()
st.subheader("Export")
d1, d2 = st.columns(2)
with d1:
    st.download_button("⬇️  Download Full Results",
                       df.to_csv(index=False), "classified_logs_full.csv",
                       "text/csv", use_container_width=True, type="primary")
with d2:
    st.download_button("⬇️  Download Filtered Results",
                       filtered.to_csv(index=False), "classified_logs_filtered.csv",
                       "text/csv", use_container_width=True)
