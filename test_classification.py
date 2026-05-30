import warnings; warnings.filterwarnings("ignore")
import threading, time
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from processor_preprocess import preprocess_log
from classify import classify_log, LLM_SOURCES

def run_batch(fname):
    df = pd.read_csv(f"resources/{fname}")
    total = len(df)

    # Preprocess
    df["cleaned"] = df["log_message"].apply(lambda x: preprocess_log(str(x).strip()))

    # Parallel classify
    llm_count  = df["source"].str.strip().isin(LLM_SOURCES).sum()
    max_workers = min(6, llm_count + 4) if llm_count > 0 else 6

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

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_classify, i, s, m)
                   for i, (s, m) in enumerate(zip(df["source"], df["cleaned"]))]
        prev = 0
        while any(not f.done() for f in futures):
            done = counter["done"]
            if done != prev:
                print(f"  {fname}: {done}/{total} done...", flush=True)
                prev = done
            time.sleep(1)

    elapsed = round(time.time() - t0, 1)
    df["label"] = [l if l is not None else "Unclassified" for l in labels]

    total_logs   = len(df)
    unclassified = (df["label"] == "Unclassified").sum()
    rate         = round((1 - unclassified / total_logs) * 100, 1)

    print(f"\n=== {fname} ({total_logs} logs, {elapsed}s) ===")
    print(f"Classified rate : {rate}%   |   Unclassified: {unclassified}/{total_logs}")
    print("\nLabel breakdown:")
    print(df["label"].value_counts().to_string())
    print("\nBy source:")
    for src, grp in df.groupby("source"):
        unc = (grp["label"] == "Unclassified").sum()
        print(f"  {src:<30} {len(grp):>4} logs  |  unclassified: {unc} ({round(unc/len(grp)*100)}%)")
    print()

for batch in ["test_batch1.csv", "test_batch2.csv"]:
    run_batch(batch)
