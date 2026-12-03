"""Main dashboard: application overview and entry points to the four modules."""

from __future__ import annotations

from html import escape

import streamlit as st

from ui.components import badge
from ui.registry import MODULES

st.markdown(
    """<div class="ai-hero">
    <h1>AI Algorithms – Interactive Problem Solver</h1>
    <p>Aplikacion interaktiv për lëndën <b>Inteligjenca Artificiale</b>. Katër probleme zgjidhen me katër
    teknika të IA-së: <b>kërkim informativ (A*)</b>, <b>logjikë propozicionale (SAT)</b>,
    <b>programim me kufizime (CSP)</b> dhe <b>metaheuristika</b>. Për secilin problem mund të ndryshoni
    inputet, të ekzekutoni algoritmin, të ndiqni hapat e tij dhe të krahasoni rezultatet.</p></div>""",
    unsafe_allow_html=True,
)

cols = st.columns(2, gap="medium")
for i, module in enumerate(MODULES):
    with cols[i % 2]:
        with st.container(border=True):
            methods = "".join(badge(m) for m in module.methods)
            features = "".join(f"<li>{escape(f)}</li>" for f in module.features)
            st.markdown(
                f"""<div class="ai-module">
                <span class="ai-num">PROBLEMI {module.number}</span>
                <h3>{escape(module.title)}</h3>
                <p class="ai-tech">{escape(module.technique)}</p>
                <p>{escape(module.summary)}</p>
                <div class="ai-badges">{methods}</div>
                <ul>{features}</ul></div>""",
                unsafe_allow_html=True,
            )
            st.page_link(module.page, label=f"Hap: {module.title}", icon=module.icon)

st.divider()
left, right = st.columns(2, gap="large")
with left:
    st.subheader("Si përdoret")
    st.markdown(
        """
1. Zgjidhni një problem nga kartat më sipër ose nga menyja anësore.
2. Lexoni përshkrimin, formulimin matematikor, algoritmin dhe kompleksitetin (tab-et në krye të faqes).
3. Ngarkoni një shembull, gjeneroni një të ri ose futni inputet tuaja.
4. Shtypni **▶ Ekzekuto** për të parë zgjidhjen, statistikat dhe kohën e ekzekutimit.
5. Ndiqni algoritmin **hap pas hapi** dhe përdorni tab-et e **krahasimit** për eksperimente.
"""
    )
with right:
    st.subheader("Parimet")
    st.markdown(
        """
- **Algoritme reale:** çdo rezultat llogaritet nga algoritmi gjatë ekzekutimit – asgjë nuk simulohet.
- **Verifikim i pavarur:** çdo zgjidhje kontrollohet veçmas kundrejt të gjitha kufizimeve të problemit.
- **Garanci të ndershme:** një zgjidhje quhet *optimale* ose një problem *pa zgjidhje* vetëm kur algoritmi
  e vërteton; përndryshe raportohet si e vlefshme ose si kufi i arritur.
- **Riprodhueshmëri:** shembujt dhe eksperimentet përdorin *seed* të fiksuar.
"""
    )
