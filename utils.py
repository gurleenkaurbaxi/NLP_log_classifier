import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from streamlit import cache_resource

# ── Palette — exact codes from DesignPixie English Pastel board ──────────────
# #fec5bb Powder Blush · #fcd5ce Almond Silk · #fae1dd Soft Blush
# #f8edeb Seashell     · #e8e8e4 Alabaster Grey · #d8e2dc Alabaster Sage
# #ece4db Soft Linen   · #ffe5d9 Powder Petal  · #ffd7ba Peach Fuzz
# #fec89a Peach Glow
# "primary" (#a85a6a) is derived deep-rose for WCAG-AA contrast on white text.
P = {
    "primary":   "#a85a6a",   # Deep Blush Rose   — buttons, headings (derived)
    "accent":    "#d8e2dc",   # Alabaster Sage     — secondary fills
    "warm":      "#fec89a",   # Peach Glow         — warm highlights
    "blush":     "#fec5bb",   # Powder Blush       — soft fills
    "cream":     "#f8edeb",   # Seashell           — page background
    "sidebar":   "#ece4db",   # Soft Linen         — sidebar
    "border":    "#fcd5ce",   # Almond Silk        — borders, dividers
    "text":      "#4a2825",   # Deep Warm Brown    — body text (derived)
    "muted":     "#b09898",   # Muted Rose         — captions (derived)
    "white":     "#ffffff",
    "petal":     "#ffe5d9",   # Powder Petal       — tab strip, light fills
    "peach":     "#ffd7ba",   # Peach Fuzz         — metric card tint
    "softblush": "#fae1dd",   # Soft Blush         — hover/active tint
    "grey":      "#e8e8e4",   # Alabaster Grey     — neutral dividers
}

LABEL_COLORS = {
    "Workflow Error":        "#c07080",   # Deep Powder Blush
    "Deprecation Warning":   "#c49050",   # Deep Peach Glow
    "User Action":           "#7890c0",   # Periwinkle
    "System Notification":   "#6a9878",   # Deep Alabaster Sage
    "HTTP Success":          "#6aa870",   # Garden Green
    "HTTP Error":            "#b87088",   # Rose Mauve
    "Security Alert":        "#9080b8",   # Soft Lavender
    "Infrastructure Event":  "#4a90a4",   # Steel Blue
    "Business Transaction":  "#8a6a2a",   # Warm Amber
    "Unclassified":          "#b09898",   # Muted Rose Gray
}

# ── Users ─────────────────────────────────────────────────────────────────────
_USERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.json")
_DEFAULTS   = {"admin": "admin@123", "analyst": "analyst@123"}

def _load_users():
    if os.path.exists(_USERS_FILE):
        with open(_USERS_FILE) as f:
            return json.load(f)
    _save_users(_DEFAULTS)
    return _DEFAULTS.copy()

def _save_users(u):
    with open(_USERS_FILE, "w") as f:
        json.dump(u, f, indent=2)

def verify_user(username, password):
    return _load_users().get(username) == password

def register_user(username, password):
    users = _load_users()
    if username in users:
        return False, "Username already taken."
    users[username] = password
    _save_users(users)
    return True, "Account created! You can now sign in."

# ── Helpers ───────────────────────────────────────────────────────────────────
def color_label(val):
    color = LABEL_COLORS.get(str(val) if val else "", P["muted"])
    return (f"background-color:{color}; color:#fff; font-weight:600;"
            f" padding:2px 10px; border-radius:4px; letter-spacing:.3px;")

def require_login():
    if not st.session_state.get("logged_in"):
        st.switch_page("app.py")
        st.stop()

def require_data():
    if "result_df" not in st.session_state:
        st.info("No classified data yet — upload and classify logs first.")
        st.page_link("pages/1_Upload.py", label="→ Go to Upload & Classify", icon="📁")
        st.stop()

# ── Global CSS ────────────────────────────────────────────────────────────────
def apply_styles():
    st.markdown(f"""
    <style>
      /* ── hide Streamlit's auto-nav ── */
      [data-testid="stSidebarNav"] {{ display:none !important; }}

      /* ── sidebar: light linen ── */
      [data-testid="stSidebar"] {{
          background: {P['sidebar']} !important;
          border-right: 1px solid {P['border']};
      }}
      [data-testid="stSidebar"] p,
      [data-testid="stSidebar"] span,
      [data-testid="stSidebar"] div,
      [data-testid="stSidebar"] label {{
          color: {P['text']} !important;
      }}
      [data-testid="stSidebar"] hr {{
          border-color: {P['border']} !important;
      }}

      /* ── page link (nav items) ── */
      [data-testid="stSidebar"] a {{
          color: {P['text']} !important;
          font-size: .92rem;
      }}
      [data-testid="stSidebar"] a:hover {{
          color: {P['primary']} !important;
      }}

      /* ── Sign Out button: Dusty Rose pill ── */
      [data-testid="stSidebar"] .stButton > button {{
          background: {P['primary']} !important;
          color: #fff !important;
          border: none !important;
          border-radius: 8px !important;
          font-weight: 600 !important;
          letter-spacing: .3px;
      }}
      [data-testid="stSidebar"] .stButton > button:hover {{
          background: #8a3a4a !important;
      }}

      /* ── headings ── */
      h1, h2 {{ color: {P['primary']} !important; }}
      h3      {{ color: {P['text']}    !important; }}

      /* ── metric values ── */
      [data-testid="stMetricValue"] {{
          color: {P['primary']} !important;
          font-weight: 700 !important;
      }}

      /* ── primary buttons (main area) ── */
      .stButton > button[kind="primary"],
      .stFormSubmitButton > button {{
          background: {P['primary']} !important;
          color: #fff !important;
          border: none !important;
          border-radius: 8px !important;
          font-weight: 700 !important;
      }}
      .stButton > button[kind="primary"]:hover,
      .stFormSubmitButton > button:hover {{
          background: #8a3a4a !important;
      }}

      /* ── dataframe ── */
      [data-testid="stDataFrame"] {{ border-radius: 8px; }}

      /* ── dividers ── */
      hr {{ border-color: {P['border']} !important; }}

      /* ── page background ── */
      .stApp {{ background: {P['cream']} !important; }}

      /* ── info / success / error boxes: tint with palette ── */
      [data-testid="stInfo"]    {{ background: {P['softblush']} !important; border-color: {P['border']} !important; }}
      [data-testid="stSuccess"] {{ background: {P['accent']} !important; }}
    </style>
    """, unsafe_allow_html=True)

# ── Sidebar nav ───────────────────────────────────────────────────────────────
NAV = [
    ("📁", "Upload & Classify", "pages/1_Upload.py"),
    ("📊", "Summary",           "pages/2_Summary.py"),
    ("🔄", "Pipeline",          "pages/3_Pipeline.py"),
    ("📈", "Charts",            "pages/4_Charts.py"),
    ("🔎", "Filter & Export",   "pages/5_Filter.py"),
    ("🛠️", "Dev Insights",      "pages/6_DevInsights.py"),
]

def sidebar_nav(active: str):
    apply_styles()
    with st.sidebar:
        st.markdown(f"""
        <div style="padding:20px 6px 6px;">
          <div style="font-size:1.25rem;font-weight:800;color:{P['primary']};
                      letter-spacing:-.3px;">🔍 Log Classifier</div>
          <div style="font-size:.75rem;color:{P['muted']};margin-top:3px;">
              NLP · Hybrid Classification
          </div>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        st.markdown(f"<div style='font-size:.68rem;letter-spacing:1.4px;"
                    f"color:{P['muted']};padding:0 4px 8px;'>NAVIGATION</div>",
                    unsafe_allow_html=True)

        for icon, label, path in NAV:
            st.page_link(path, label=f"{icon}  {label}", use_container_width=True)

        st.divider()

        uname = st.session_state.get("username", "")
        st.markdown(f"<div style='font-size:.83rem;color:{P['text']};padding:4px;'>"
                    f"👤 Signed in as <b>{uname}</b></div>", unsafe_allow_html=True)

        if st.button("Sign Out", use_container_width=True):
            st.session_state.clear()
            st.switch_page("app.py")

@cache_resource(show_spinner="Loading NLP models…")
def load_models():
    from classify import classify_log
    return classify_log
