"""Main dashboard: application overview and entry points to the four modules."""

from __future__ import annotations

from html import escape

import streamlit as st

from ui.components import badge
from ui.registry import MODULES

st.markdown(
    """<div class="ai-hero">
    <h1>AI Algorithms – Interactive Problem Solver</h1>
    <p>Aplikacion interaktiv për lëndën <b>Inteligjenca Artificiale</b>. Katër probleme
    klasike zgjidhen me katër teknika të ndryshme të IA-së: kërkim informativ,
    logjikë propozicionale, programim me kufizime dhe metaheuristika.</p></div>""",
    unsafe_allow_html=True,
)

cols = st.columns(2)
for i, module in enumerate(MODULES):
    status = badge("Gati", "ok") if module.ready else badge("Në zhvillim", "warn")
    with cols[i % 2]:
        st.markdown(
            f"""<div class="ai-card">
            <span class="ai-num">MODULI {module.number}</span>
            <h3>{escape(module.title)}</h3>
            <div style="margin-bottom:.5rem">{badge(module.technique)}{status}</div>
            <p>{escape(module.summary)}</p></div>""",
            unsafe_allow_html=True,
        )
        st.page_link(module.page, label=f"Hap modulin {module.number}", icon=module.icon)
        st.write("")

st.divider()
st.subheader("Si përdoret aplikacioni")
st.markdown(
    """
1. Zgjidhni një problem nga menyja anësore ose nga kartat më sipër.
2. Lexoni përshkrimin, formulimin matematikor dhe shpjegimin e algoritmit.
3. Ndryshoni parametrat ose gjeneroni një shembull të ri.
4. Shtypni **Ekzekuto** për të parë zgjidhjen, statistikat reale dhe kohën e ekzekutimit.
5. Ndiqni hapat e algoritmit në pamjen hap-pas-hapi, kur janë të disponueshëm.

**Parimet akademike:** algoritmet ekzekutohen realisht; rezultatet janë të riprodhueshme
me *seed* të fiksuar; një zgjidhje quhet *optimale* ose një problem *pa zgjidhje* vetëm
kur algoritmi e vërteton këtë.
"""
)
