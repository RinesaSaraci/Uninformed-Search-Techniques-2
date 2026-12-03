"""Global CSS for a consistent, modern look (works in light and dark theme)."""

from __future__ import annotations

import streamlit as st

_CSS = """
<style>
:root { --ai-accent: #4F46E5; --ai-radius: 14px; }

.block-container { padding-top: 2.2rem; max-width: 1200px; }

.ai-hero {
  padding: 1.6rem 1.8rem; border-radius: var(--ai-radius);
  background: linear-gradient(135deg, rgba(79,70,229,.14), rgba(14,165,233,.10));
  border: 1px solid rgba(79,70,229,.25); margin-bottom: 1.2rem;
}
.ai-hero h1 { margin: 0 0 .35rem 0; font-size: 2rem; line-height: 1.2; }
.ai-hero p  { margin: 0; opacity: .85; font-size: 1.02rem; }

.ai-badge {
  display: inline-block; padding: .18rem .65rem; border-radius: 999px;
  font-size: .78rem; font-weight: 600; letter-spacing: .02em;
  background: rgba(79,70,229,.14); color: var(--ai-accent);
  border: 1px solid rgba(79,70,229,.30); margin-right: .35rem;
}
.ai-badge.ok   { background: rgba(22,163,74,.12); color: #16a34a; border-color: rgba(22,163,74,.35); }
.ai-badge.warn { background: rgba(217,119,6,.12); color: #d97706; border-color: rgba(217,119,6,.35); }
.ai-badge.err  { background: rgba(220,38,38,.12); color: #dc2626; border-color: rgba(220,38,38,.35); }

.ai-module { min-height: 15.5rem; }
.ai-module h3 { margin: .2rem 0 .1rem 0; font-size: 1.25rem; }
.ai-module .ai-num { font-size: .75rem; opacity: .6; font-weight: 700; letter-spacing: .06em; }
.ai-module .ai-tech { margin: 0 0 .5rem 0; color: var(--ai-accent); font-weight: 600; font-size: .92rem; }
.ai-module p { margin: 0 0 .6rem 0; opacity: .88; font-size: .93rem; }
.ai-module .ai-badges { margin-bottom: .55rem; }
.ai-module .ai-badges .ai-badge { margin-bottom: .3rem; }
.ai-module ul { margin: 0; padding-left: 1.1rem; font-size: .9rem; opacity: .9; }
.ai-module li { margin-bottom: .15rem; }

div[data-testid="stMetric"] {
  border: 1px solid rgba(128,128,128,.25); border-radius: var(--ai-radius);
  padding: .7rem .9rem; background: rgba(128,128,128,.04);
}
</style>
"""


def apply_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
