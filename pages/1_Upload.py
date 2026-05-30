import os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.express as px
from concurrent.futures import ThreadPoolExecutor
from utils import require_login, sidebar_nav, load_models, P

st.set_page_config(page_title="Upload & Classify · Log Classifier", page_icon="📁", layout="wide")
require_login()
sidebar_nav("Upload & Classify")

st.markdown(f"<h2 style='color:{P['primary']}'>📁 Upload & Classify</h2>", unsafe_allow_html=True)
st.markdown("Upload a CSV with **`source`** and **`log_message`** columns. "
            "The pipeline preprocesses each log, then classifies it via Regex → BERT → LLM.")

uploaded = st.file_uploader("Drop your log CSV here", type=["csv"], label_visibility="collapsed")

if uploaded:
    try:
        df = pd.read_csv(uploaded)
    except Exception as e:
        st.error(f"Could not read file: {e}"); st.stop()

    if "source" not in df.columns or "log_message" not in df.columns:
        st.error("CSV must contain `source` and `log_message` columns."); st.stop()

    # ── Preview ───────────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### Dataset Preview")

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Logs",     len(df))
    m2.metric("Unique Sources", df["source"].nunique())
    m3.metric("Sources",        "  ·  ".join(df["source"].str.strip().unique()[:4]))

    st.dataframe(df, use_container_width=True, hide_index=True)

    src_counts = df["source"].str.strip().value_counts().reset_index()
    src_counts.columns = ["Source", "Count"]
    fig = px.pie(src_counts, names="Source", values="Count",
                 title="Log Distribution by Source", hole=0.42,
                 color_discrete_sequence=["#2C3E6B","#5B7F6E","#722F37","#B8730A","#553C8B"])
    fig.update_layout(margin=dict(t=50, b=20),
                      legend=dict(orientation="h", yanchor="bottom", y=-0.28, xanchor="center", x=0.5))
    fig.update_traces(textinfo="label+percent")
    _, c, _ = st.columns([1, 2, 1])
    with c:
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ── Classify ──────────────────────────────────────────────────────────────
    if st.button("⚡  Preprocess & Classify", type="primary", use_container_width=True):
        from processor_preprocess import preprocess_log
        from classify import classify_log, LLM_SOURCES
        load_models()

        total = len(df)

        # ─ Stage 1: Preprocess ─────────────────────────────────────────────
        st.markdown("#### ⚙️ Processing")
        bar    = st.progress(0)
        status = st.empty()

        cleaned = []
        for i, raw in enumerate(df["log_message"]):
            cleaned.append(preprocess_log(str(raw).strip()))
            pct = int((i + 1) / total * 50)
            bar.progress(pct, text=f"Preprocessing log {i+1} of {total}…")

        # ─ Stage 2: Classify (parallel) ────────────────────────────────────
        llm_count   = sum(1 for s in df["source"] if str(s).strip() in LLM_SOURCES)
        max_workers = min(6, llm_count + 4) if llm_count > 0 else 6

        bar.progress(50, text=f"Classifying {total} logs using {max_workers} threads…")

        labels  = [None] * total
        counter = {"done": 0}
        lock    = threading.Lock()

        def _classify(idx, src, msg):
            try:
                label = classify_log(str(src).strip(), msg)
            except Exception:
                label = "Unclassified"
            with lock:
                labels[idx] = label
                counter["done"] += 1

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_classify, i, s, m)
                       for i, (s, m) in enumerate(zip(df["source"], cleaned))]
            while any(not f.done() for f in futures):
                done = counter["done"]
                pct  = 50 + int(done / total * 50)
                bar.progress(pct, text=f"Classifying — {done} / {total} done ({max_workers} threads)…")
                time.sleep(0.25)

        bar.progress(100, text="Done!")
        time.sleep(0.4)
        bar.empty()
        status.empty()

        df["cleaned_message"] = cleaned
        df["target_label"]    = [l if l is not None else "Unclassified" for l in labels]
        st.session_state["result_df"] = df

        st.success(f"✅  {total} logs classified — {llm_count} via LLM, "
                   f"{total - llm_count} via Regex / BERT.")
        st.info("Use the sidebar to explore **Summary**, **Pipeline**, **Charts**, or **Filter & Export**.")
