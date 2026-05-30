import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from utils import verify_user, register_user, P

st.set_page_config(
    page_title="Log Classifier",
    page_icon="🔍",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(f"""
<style>
  /* ── hide sidebar on login page ── */
  [data-testid="stSidebar"],
  [data-testid="stSidebarNav"],
  [data-testid="stSidebarCollapsedControl"] {{ display:none !important; }}

  /* ── page: cream background, single centred card ── */
  .stApp {{ background: {P['cream']}; }}
  .block-container {{
      max-width: 480px !important;
      margin-top: 2.5rem !important;
      padding: 2.4rem 2.2rem 2.8rem !important;
      background: {P['white']} !important;
      border-radius: 20px !important;
      border: 1.5px solid {P['border']} !important;
      box-shadow: 0 8px 36px rgba(155,123,140,.13) !important;
  }}

  /* ── collapse EVERY inner box so only the card above shows ── */
  [data-testid="stVerticalBlockBorderWrapper"] > div {{
      border: none !important;
      box-shadow: none !important;
      padding: 0 !important;
      background: transparent !important;
  }}
  [data-baseweb="tab-panel"],
  [role="tabpanel"] {{
      background: transparent !important;
      border: none !important;
      padding: 0 !important;
  }}
  [data-testid="stForm"] {{
      border: none !important;
      background: transparent !important;
      padding: 0 !important;
  }}

  /* ── tab strip ── */
  [data-baseweb="tab-list"] {{
      background: {P['petal']} !important;
      border-radius: 10px !important;
      padding: 4px !important;
      gap: 4px !important;
  }}
  [data-baseweb="tab"] {{
      border-radius: 7px !important;
      font-weight: 600 !important;
      font-size: .92rem !important;
      color: {P['text']} !important;
      padding: 6px 28px !important;
  }}
  [aria-selected="true"][data-baseweb="tab"] {{
      background: {P['white']} !important;
      color: {P['primary']} !important;
      box-shadow: 0 1px 4px rgba(0,0,0,.08) !important;
  }}

  /* ── text inputs ── */
  input[type="text"], input[type="password"] {{
      border-radius: 8px !important;
      border: 1.5px solid {P['border']} !important;
      background: {P['white']} !important;
      font-size: .93rem !important;
  }}
  input:focus {{ border-color: {P['primary']} !important; outline:none !important; }}

  /* ── submit buttons (form) ── */
  .stFormSubmitButton > button {{
      background: {P['primary']} !important;
      color: #fff !important;
      border: none !important;
      border-radius: 10px !important;
      padding: .65rem 1rem !important;
      font-weight: 700 !important;
      font-size: .95rem !important;
      letter-spacing: .3px !important;
      width: 100% !important;
      margin-top: .3rem !important;
  }}
  .stFormSubmitButton > button:hover {{
      background: #8a3a4a !important;
  }}
</style>
""", unsafe_allow_html=True)

if st.session_state.get("logged_in"):
    st.switch_page("pages/1_Upload.py")

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="text-align:center; padding:4px 0 28px;">
  <div style="font-size:2.6rem; margin-bottom:10px;">🔍</div>
  <div style="font-size:1.75rem; font-weight:800; color:{P['primary']};
              letter-spacing:-.4px; line-height:1.25;">
      Log Classification System
  </div>
  <div style="color:{P['muted']}; font-size:.82rem; margin-top:6px; letter-spacing:.5px;">
      Hybrid NLP pipeline &nbsp;·&nbsp; Regex &nbsp;·&nbsp; BERT &nbsp;·&nbsp; LLM
  </div>
</div>
""", unsafe_allow_html=True)

st.divider()

# ── Auth tabs ─────────────────────────────────────────────────────────────────
tab_in, tab_up = st.tabs(["  Sign In  ", "  Create Account  "])

# ── Sign In ───────────────────────────────────────────────────────────────────
with tab_in:
    st.markdown("<br>", unsafe_allow_html=True)
    with st.form("signin"):
        si_u = st.text_input("Username", placeholder="Enter your username")
        si_p = st.text_input("Password", type="password", placeholder="Enter your password")
        st.markdown(" ")
        go = st.form_submit_button("Sign In  →", use_container_width=True, type="primary")

    if go:
        if si_u and si_p:
            if verify_user(si_u, si_p):
                st.session_state["logged_in"] = True
                st.session_state["username"]  = si_u
                st.switch_page("pages/1_Upload.py")
            else:
                st.error("Incorrect username or password.")
        else:
            st.warning("Please fill in both fields.")

    st.markdown(f"""
    <div style="text-align:center; color:{P['muted']}; font-size:.76rem;
                margin-top:12px;">
        Demo &nbsp;→&nbsp; <b>admin</b> / <b>admin@123</b>
    </div>
    """, unsafe_allow_html=True)

# ── Create Account ────────────────────────────────────────────────────────────
with tab_up:
    st.markdown("<br>", unsafe_allow_html=True)
    with st.form("signup"):
        su_u  = st.text_input("Username",         placeholder="Choose a username")
        su_p  = st.text_input("Password",         placeholder="Min. 6 characters",  type="password")
        su_p2 = st.text_input("Confirm password", placeholder="Repeat password",     type="password")
        st.markdown(" ")
        reg = st.form_submit_button("Create Account  →", use_container_width=True, type="primary")

    if reg:
        if not (su_u and su_p and su_p2):
            st.warning("Please fill in all fields.")
        elif len(su_p) < 6:
            st.error("Password must be at least 6 characters.")
        elif su_p != su_p2:
            st.error("Passwords do not match.")
        else:
            ok, msg = register_user(su_u, su_p)
            st.success(msg) if ok else st.error(msg)
