"""Entry point of the Streamlit application.

Run with:
    streamlit run app.py

This file only configures the page, applies the theme and builds the
navigation from ``ui.registry.MODULES``. All algorithm logic lives in the
``ai_solver`` package and all page logic in ``ui/pages``.
"""

from __future__ import annotations

import streamlit as st

from ui.registry import MODULES
from ui.theme import apply_theme

st.set_page_config(
    page_title="AI Algorithms – Interactive Problem Solver",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_theme()

pages = {
    "Përmbledhje": [
        st.Page("ui/pages/dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
    ],
    "Problemet": [
        st.Page(m.page, title=f"{m.number}. {m.title}", icon=m.icon, url_path=m.key)
        for m in MODULES
    ],
}

with st.sidebar:
    st.markdown("### 🧠 AI Problem Solver")
    st.caption("Inteligjenca Artificiale – projekt universitar")

st.navigation(pages).run()
