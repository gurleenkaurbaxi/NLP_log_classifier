import os, re, json, io, time, textwrap, requests, unicodedata
from datetime import datetime
from dotenv import load_dotenv
from fpdf import FPDF

load_dotenv()
_GROQ_KEY = os.environ.get("GROQ_API_KEY")
_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

ERROR_LABELS = {"Workflow Error", "Security Alert", "HTTP Error"}

_UNICODE_MAP = str.maketrans({
    "—": "--", "–": "-", "‘": "'", "’": "'",
    "“": '"',  "”": '"', "•": "*", "…": "...",
    "·": ".",  "’": "'", " ": " ", "→": "->",
    "✔": "OK", "✘": "X",
})

def _safe(text: str) -> str:
    if not text:
        return ""
    text = str(text).translate(_UNICODE_MAP)
    return unicodedata.normalize("NFKD", text).encode("latin-1", "replace").decode("latin-1")

# ── Palette (matches app) ─────────────────────────────────────────────────────
_C = {
    "primary":  (168,  90, 106),   # Deep Blush Rose
    "dark":     ( 74,  40,  37),   # Deep Warm Brown
    "muted":    (176, 152, 152),   # Muted Rose
    "cream":    (248, 237, 235),   # Seashell
    "white":    (255, 255, 255),
    "critical": (192,  57,  43),   # Red
    "warning":  (230, 126,  34),   # Orange
    "healthy":  ( 39, 174,  96),   # Green
    "neutral":  (149, 165, 166),   # Grey
    "light":    (236, 228, 219),   # Soft Linen
    "border":   (252, 213, 206),   # Almond Silk
}


# ── LLM content generation ────────────────────────────────────────────────────
def build_report_content(df) -> dict:
    total = len(df)
    label_dist = df["target_label"].value_counts().to_dict()
    sources    = df["source"].str.strip().unique().tolist()
    err_ct     = int(df["target_label"].isin(ERROR_LABELS).sum())
    unc_ct     = int((df["target_label"] == "Unclassified").sum())
    error_rate = round(err_ct / total * 100, 1)

    src_lines = []
    for src, grp in df.groupby(df["source"].str.strip()):
        n   = len(grp)
        err = int(grp["target_label"].isin(ERROR_LABELS).sum())
        unc = int((grp["target_label"] == "Unclassified").sum())
        src_lines.append(
            f"  - {src}: {n} logs, {err} errors ({round(err/n*100)}%), "
            f"{unc} unclassified ({round(unc/n*100)}%)"
        )

    top_errors = (
        df[df["target_label"].isin(ERROR_LABELS)]
        .groupby("log_message")
        .size()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
    )
    error_lines = [
        f"  - [{row['target_label'] if 'target_label' in df.columns else ''}] "
        f"{str(row['log_message'])[:120]}  (×{row[0]})"
        for _, row in df[df["target_label"].isin(ERROR_LABELS)]
        .assign(msg=df["log_message"])
        .groupby(["log_message", "target_label"])
        .size()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
        .iterrows()
    ] if err_ct > 0 else ["  None"]

    prompt = f"""You are a senior site-reliability engineer writing a formal incident report.
Given the log classification data below, produce a JSON object (and ONLY the JSON — no markdown fences).

=== LOG DATA SUMMARY ===
Total logs      : {total}
Error / alert % : {error_rate}%
Unclassified %  : {round(unc_ct/total*100,1)}%
Sources         : {', '.join(sources)}

Label distribution:
{chr(10).join(f'  - {k}: {v} ({round(v/total*100,1)}%)' for k, v in sorted(label_dist.items(), key=lambda x: -x[1]))}

Per-source breakdown:
{chr(10).join(src_lines)}

Top error messages:
{chr(10).join(error_lines)}

=== REQUIRED JSON KEYS ===
{{
  "overall_risk_level": "Low" | "Medium" | "High" | "Critical",
  "executive_summary": "3-4 sentence formal paragraph summarising system health",
  "severity_assessment": "2-3 sentence assessment of severity and business impact",
  "user_impact": "2-3 sentences on how end users are affected",
  "affected_systems": ["list", "of", "affected", "system/service names"],
  "timeline_of_events": ["Bullet 1: what the logs indicate happened first", "Bullet 2: ...", "...up to 5 bullets"],
  "root_cause_hypotheses": [
    {{"hypothesis": "...", "evidence": "...", "likelihood": "High|Medium|Low"}},
    ...up to 3
  ],
  "recommended_actions": [
    {{"action": "...", "priority": "Immediate|Short-term|Long-term", "expected_outcome": "..."}},
    ...up to 5
  ],
  "prevention_recommendations": ["1-line recommendation", ...up to 4],
  "incident_severity_label": "SEV-1" | "SEV-2" | "SEV-3" | "SEV-4"
}}

Use formal, concise engineering language. Be specific, not generic.
"""

    headers = {"Authorization": f"Bearer {_GROQ_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 4096,
    }
    for attempt in range(3):
        try:
            resp = requests.post(_GROQ_URL, json=payload, headers=headers, timeout=60)
            resp.raise_for_status()
            raw = resp.json()["choices"][0]["message"]["content"].strip()
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            return json.loads(raw)
        except Exception:
            if attempt == 2:
                return _fallback_content(total, error_rate, sources)
            time.sleep(2 ** attempt)


def _fallback_content(total, error_rate, sources):
    return {
        "overall_risk_level": "Medium",
        "executive_summary": (
            "An automated log classification analysis has been completed. "
            f"A total of {total} log entries were processed across "
            f"{len(sources)} source system(s). "
            "Manual review of flagged items is recommended."
        ),
        "severity_assessment": "Severity analysis unavailable — LLM call failed. Review raw data.",
        "user_impact": "User impact analysis unavailable. Refer to error logs for details.",
        "affected_systems": sources,
        "timeline_of_events": ["Log data collected and processed.", "Classification completed."],
        "root_cause_hypotheses": [
            {"hypothesis": "Analysis unavailable", "evidence": "LLM call failed", "likelihood": "N/A"}
        ],
        "recommended_actions": [
            {"action": "Review error logs manually", "priority": "Immediate", "expected_outcome": "Identify root cause"}
        ],
        "prevention_recommendations": ["Enable automated alerting for error rate spikes."],
        "incident_severity_label": "SEV-3",
    }


# ── PDF builder ───────────────────────────────────────────────────────────────
class _PDF(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(20, 15, 20)
        self._footer_text = ""

    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(*_C["primary"])
        self.rect(0, 0, 210, 10, "F")
        self.set_font("Helvetica", "B", 7)
        self.set_text_color(*_C["white"])
        self.set_y(2)
        self.cell(0, 6, "INCIDENT REPORT  -  LOG CLASSIFICATION ANALYSIS", align="C")
        self.set_y(12)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 7)
        self.set_text_color(*_C["muted"])
        self.cell(0, 5, _safe(f"Page {self.page_no()}  -  {self._footer_text}"), align="C")

    # ── Low-level helpers ─────────────────────────────────────────────────────
    def _rgb(self, key):
        return _C[key]

    def section_banner(self, title: str):
        self.ln(4)
        self.set_fill_color(*_C["light"])
        self.set_draw_color(*_C["border"])
        self.set_text_color(*_C["primary"])
        self.set_font("Helvetica", "B", 10)
        self.cell(0, 8, f"  {_safe(title)}", border="LB", fill=True, ln=True)
        self.ln(2)

    def body_text(self, text: str, indent=0):
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(*_C["dark"])
        self.set_x(self.l_margin + indent)
        self.multi_cell(self.epw - indent, 5.5, _safe(text))
        self.ln(1)

    def bullet(self, text: str, indent=4):
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(*_C["dark"])
        bx = self.l_margin + indent
        self.set_x(bx)
        self.cell(4, 5.5, chr(149))
        self.multi_cell(self.epw - indent - 4, 5.5, _safe(text))

    def kv_row(self, key: str, value: str, fill=False):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*_C["primary"])
        fill_color = _C["cream"] if fill else _C["white"]
        self.set_fill_color(*fill_color)
        self.set_x(self.l_margin)
        self.cell(52, 6.5, _safe(key), fill=fill, border=0)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*_C["dark"])
        self.multi_cell(self.epw - 52, 6.5, _safe(value), fill=fill)

    def chip(self, text: str, color_key: str):
        r, g, b = _C[color_key]
        self.set_fill_color(r, g, b)
        self.set_text_color(*_C["white"])
        self.set_font("Helvetica", "B", 9)
        w = self.get_string_width(_safe(text)) + 8
        self.cell(w, 7, _safe(text), fill=True, border=0, ln=False)

    def table_header(self, cols: list, widths: list):
        self.set_fill_color(*_C["primary"])
        self.set_text_color(*_C["white"])
        self.set_font("Helvetica", "B", 8.5)
        for col, w in zip(cols, widths):
            self.cell(w, 7, _safe(col), border=1, fill=True)
        self.ln()

    def table_row(self, cells: list, widths: list, fill=False):
        self.set_fill_color(*(_C["cream"] if fill else _C["white"]))
        self.set_text_color(*_C["dark"])
        self.set_font("Helvetica", "", 8.5)
        max_lines = 1
        for cell_text, w in zip(cells, widths):
            lines = len(textwrap.wrap(str(cell_text), int(w / 2.1))) or 1
            max_lines = max(max_lines, lines)
        row_h = max_lines * 5
        x0, y0 = self.get_x(), self.get_y()
        for cell_text, w in zip(cells, widths):
            self.multi_cell(w, 5, _safe(str(cell_text)), border=1, fill=fill)
            self.set_xy(x0 + sum(widths[:cells.index(cell_text) + 1]), y0)
        self.set_xy(self.l_margin, y0 + row_h)


# ── Cover page ────────────────────────────────────────────────────────────────
def _cover(pdf: _PDF, df, report: dict, ts: str):
    pdf.add_page()
    # Header bar
    pdf.set_fill_color(*_C["primary"])
    pdf.rect(0, 0, 210, 48, "F")

    # Title
    pdf.set_y(10)
    pdf.set_x(0)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*_C["white"])
    pdf.cell(210, 10, "INCIDENT REPORT", align="C", ln=True)
    pdf.set_x(0)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(210, 7, "Log Classification Analysis", align="C", ln=True)
    pdf.set_x(0)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(210, 6, "NLP - Hybrid Classification System", align="C", ln=True)

    # Severity chip on cover
    sev_label = report.get("incident_severity_label", "SEV-3")
    risk      = report.get("overall_risk_level", "Medium")
    risk_col  = {"Critical": "critical", "High": "critical", "Medium": "warning",
                 "Low": "healthy"}.get(risk, "neutral")

    pdf.set_y(55)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*_C["dark"])
    pdf.cell(pdf.epw, 8, _safe(f"{sev_label}  -  Risk Level: {risk}"), align="C", ln=True)

    # Horizontal divider
    pdf.set_draw_color(*_C["border"])
    pdf.set_line_width(0.5)
    pdf.line(20, 70, 190, 70)

    # Meta table
    total    = len(df)
    sources  = df["source"].str.strip().unique().tolist()
    err_ct   = int(df["target_label"].isin(ERROR_LABELS).sum())
    unc_ct   = int((df["target_label"] == "Unclassified").sum())

    pdf.set_y(76)
    meta = [
        ("Generated On",       ts),
        ("Reporting System",   "NLP Log Classification - Hybrid Pipeline"),
        ("Total Logs Analysed",f"{total:,}"),
        ("Sources Covered",    ", ".join(sources)),
        ("Error / Alert Count",f"{err_ct} ({round(err_ct/total*100,1)}% of total)"),
        ("Unclassified Logs",  f"{unc_ct} ({round(unc_ct/total*100,1)}% of total)"),
    ]
    for i, (k, v) in enumerate(meta):
        pdf.kv_row(k + ":", v, fill=(i % 2 == 0))

    # Divider
    pdf.ln(4)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())

    # Disclaimer
    pdf.ln(4)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "I", 7.5)
    pdf.set_text_color(*_C["muted"])
    pdf.multi_cell(pdf.epw, 4.5,
        "This report is auto-generated by an NLP classification pipeline. "
        "LLM-assisted analysis uses the Groq API (Llama 3.3 70B). "
        "All findings should be validated by a qualified engineer before action is taken.")


# ── Section builders ──────────────────────────────────────────────────────────
def _section_executive(pdf: _PDF, report: dict):
    pdf.section_banner("1.  Executive Summary")
    pdf.body_text(report.get("executive_summary", "Not available."))

    pdf.section_banner("2.  Severity Assessment")
    pdf.body_text(report.get("severity_assessment", "Not available."))


def _section_user_impact(pdf: _PDF, report: dict):
    pdf.section_banner("3.  User Impact")
    pdf.body_text(report.get("user_impact", "Not available."))


def _section_affected_systems(pdf: _PDF, report: dict):
    pdf.section_banner("4.  Affected Systems")
    systems = report.get("affected_systems", [])
    if isinstance(systems, list):
        for s in systems:
            pdf.bullet(str(s))
    else:
        pdf.body_text(str(systems))
    pdf.ln(1)


def _section_timeline(pdf: _PDF, report: dict):
    pdf.section_banner("5.  Timeline of Events")
    events = report.get("timeline_of_events", [])
    for i, ev in enumerate(events, 1):
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*_C["primary"])
        pdf.set_x(pdf.l_margin)
        pdf.cell(12, 5.5, f"[{i}]")
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(*_C["dark"])
        pdf.multi_cell(pdf.epw - 12, 5.5, _safe(str(ev)))
    pdf.ln(1)


def _section_root_cause(pdf: _PDF, report: dict):
    pdf.section_banner("6.  Root Cause Hypotheses")
    hypotheses = report.get("root_cause_hypotheses", [])
    likelihood_col = {"High": "critical", "Medium": "warning", "Low": "healthy"}

    for i, h in enumerate(hypotheses, 1):
        if not isinstance(h, dict):
            pdf.bullet(str(h))
            continue
        # Hypothesis header
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(*_C["dark"])
        pdf.set_x(pdf.l_margin)
        likelihood = h.get("likelihood", "Medium")
        col_key    = likelihood_col.get(likelihood, "neutral")
        lbl        = f"Hypothesis {i}  [{likelihood} likelihood]"
        pdf.cell(pdf.epw, 6, _safe(lbl), ln=True)
        # Evidence
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(*_C["muted"])
        pdf.set_x(pdf.l_margin + 4)
        pdf.multi_cell(pdf.epw - 4, 5, _safe(f"Evidence: {h.get('evidence', '')}"))
        # Hypothesis text
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(*_C["dark"])
        pdf.set_x(pdf.l_margin + 4)
        pdf.multi_cell(pdf.epw - 4, 5.5, _safe(h.get("hypothesis", "")))
        pdf.ln(2)


def _section_actions(pdf: _PDF, report: dict):
    pdf.section_banner("7.  Recommended Actions")
    actions = report.get("recommended_actions", [])

    priority_col = {"Immediate": "critical", "Short-term": "warning", "Long-term": "healthy"}
    col_w = [170 - 32 - 22, 32, 22]  # action, outcome abbrev, priority
    pdf.table_header(["Action", "Priority", ""], [112, 32, 22])

    for i, a in enumerate(actions):
        if not isinstance(a, dict):
            pdf.bullet(str(a))
            continue
        priority   = _safe(a.get("priority", "Short-term"))
        col_key    = priority_col.get(priority, "neutral")
        r, g, b    = _C[col_key]

        fill = (i % 2 == 0)
        bg   = _C["cream"] if fill else _C["white"]
        pdf.set_fill_color(*bg)
        pdf.set_text_color(*_C["dark"])
        pdf.set_font("Helvetica", "", 8.5)

        x0, y0 = pdf.get_x(), pdf.get_y()
        # Action cell (multi-line)
        pdf.multi_cell(112, 5, _safe(a.get("action", "")), border=1, fill=fill)
        h_action = pdf.get_y() - y0

        # Priority cell
        pdf.set_xy(x0 + 112, y0)
        pdf.set_fill_color(r, g, b)
        pdf.set_text_color(*_C["white"])
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(32, h_action, priority, border=1, fill=True, align="C")

        # Seq number
        pdf.set_xy(x0 + 144, y0)
        pdf.set_fill_color(*bg)
        pdf.set_text_color(*_C["muted"])
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(22, h_action, f"#{i+1}", border=1, fill=True, align="C")

        pdf.set_xy(pdf.l_margin, y0 + h_action)

    pdf.ln(2)

    # Expected outcomes as bullets below
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*_C["primary"])
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 6, "Expected Outcomes", ln=True)
    for a in actions:
        if isinstance(a, dict) and a.get("expected_outcome"):
            pdf.bullet(_safe(a["expected_outcome"]))
    pdf.ln(1)


def _section_prevention(pdf: _PDF, report: dict):
    pdf.section_banner("8.  Prevention Recommendations")
    recs = report.get("prevention_recommendations", [])
    for rec in recs:
        pdf.bullet(str(rec))
    pdf.ln(1)


def _section_label_distribution(pdf: _PDF, df):
    pdf.section_banner("9.  Label Distribution")
    total  = len(df)
    counts = df["target_label"].value_counts()

    col_w = [80, 22, 22, 46]
    pdf.table_header(["Label", "Count", "Share", "Bar"], col_w)

    for i, (label, cnt) in enumerate(counts.items()):
        pct  = round(cnt / total * 100, 1)
        bar  = "|" * int(pct / 3)
        fill = (i % 2 == 0)
        bg   = _C["cream"] if fill else _C["white"]
        pdf.set_fill_color(*bg)
        pdf.set_text_color(*_C["dark"])
        pdf.set_font("Helvetica", "", 8.5)
        y0 = pdf.get_y()
        pdf.cell(80, 6, _safe(str(label)), border=1, fill=fill)
        pdf.cell(22, 6, str(cnt),          border=1, fill=fill, align="R")
        pdf.cell(22, 6, f"{pct}%",         border=1, fill=fill, align="R")
        pdf.set_font("Courier", "", 7)
        pdf.set_text_color(*_C["primary"])
        pdf.cell(46, 6, bar[:20],          border=1, fill=fill)
        pdf.ln()

    pdf.ln(2)


def _section_source_health(pdf: _PDF, df):
    pdf.section_banner("10.  Per-Source Health Summary")
    col_w = [56, 18, 22, 22, 52]
    pdf.table_header(["Source", "Logs", "Errors", "Unclas.", "Top Label"], col_w)

    sources = sorted(df["source"].str.strip().unique())
    for i, src in enumerate(sources):
        grp   = df[df["source"].str.strip() == src]
        n     = len(grp)
        err   = int(grp["target_label"].isin(ERROR_LABELS).sum())
        unc   = int((grp["target_label"] == "Unclassified").sum())
        top   = grp["target_label"].value_counts().idxmax()
        fill  = (i % 2 == 0)
        bg    = _C["cream"] if fill else _C["white"]
        pdf.set_fill_color(*bg)
        pdf.set_text_color(*_C["dark"])
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(56, 6, _safe(str(src)[:28]),                  border=1, fill=fill)
        pdf.cell(18, 6, str(n),                               border=1, fill=fill, align="R")
        pdf.cell(22, 6, f"{err} ({round(err/n*100)}%)",       border=1, fill=fill, align="R")
        pdf.cell(22, 6, f"{unc} ({round(unc/n*100)}%)",       border=1, fill=fill, align="R")
        pdf.set_font("Helvetica", "I", 8)
        pdf.cell(52, 6, _safe(str(top)[:26]),                  border=1, fill=fill)
        pdf.ln()
    pdf.ln(2)


# ── Public API ────────────────────────────────────────────────────────────────
def generate_pdf(df, report_content: dict) -> bytes:
    ts  = datetime.now().strftime("%Y-%m-%d  %H:%M UTC")
    pdf = _PDF()
    pdf._footer_text = ts

    # Cover
    _cover(pdf, df, report_content, ts)

    # Body pages
    pdf.add_page()
    _section_executive(pdf, report_content)
    _section_user_impact(pdf, report_content)

    pdf.add_page()
    _section_affected_systems(pdf, report_content)
    _section_timeline(pdf, report_content)

    pdf.add_page()
    _section_root_cause(pdf, report_content)

    pdf.add_page()
    _section_actions(pdf, report_content)
    _section_prevention(pdf, report_content)

    pdf.add_page()
    _section_label_distribution(pdf, df)
    _section_source_health(pdf, df)

    return bytes(pdf.output())
