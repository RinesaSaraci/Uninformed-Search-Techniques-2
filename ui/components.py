"""Reusable Streamlit widgets shared by all problem pages.

Every page follows the same layout so the app feels consistent:

    page_header()        title, technique badge, short goal
    theory_tabs()        Problemi / Formulimi / Algoritmi / Kompleksiteti
    control_bar()        Ekzekuto / Rivendos / Gjenero shembull
    <problem-specific inputs and visualisation>
    result_summary()     status, execution time, real statistics
    trace_viewer()       algorithm steps, when recorded
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

import pandas as pd
import streamlit as st

from ai_solver.common import SolverResult, Status, TraceStep

from .registry import ModuleInfo

# Albanian labels + badge style for each solver status.
STATUS_LABELS: dict[Status, tuple[str, str]] = {
    Status.OPTIMAL: ("Zgjidhje optimale (e vërtetuar)", "ok"),
    Status.FEASIBLE: ("Zgjidhje e vlefshme", "ok"),
    Status.INFEASIBLE: ("Nuk ekziston zgjidhje (e vërtetuar)", "err"),
    Status.LIMIT_REACHED: ("U arrit kufiri – pa zgjidhje përfundimtare", "warn"),
    Status.ERROR: ("Gabim në input ose ekzekutim", "err"),
}


def badge(text: str, kind: str = "") -> str:
    return f'<span class="ai-badge {kind}">{escape(text)}</span>'


def page_header(module: ModuleInfo, goal: str) -> None:
    """Hero block with the module title, technique and goal."""
    st.markdown(
        f"""<div class="ai-hero">
        <div>{badge(f"Moduli {module.number}")}{badge(module.technique)}</div>
        <h1>{escape(module.title)}</h1>
        <p>{escape(goal)}</p></div>""",
        unsafe_allow_html=True,
    )


def theory_tabs(
    problem: str,
    formulation: str,
    algorithm: str,
    complexity: str,
) -> None:
    """Academic explanation in four tabs. Arguments are Markdown (LaTeX allowed)."""
    tabs = st.tabs(["📘 Problemi", "🧮 Formulimi", "⚙️ Algoritmi", "📈 Kompleksiteti"])
    for tab, body in zip(tabs, (problem, formulation, algorithm, complexity)):
        with tab:
            st.markdown(body)


@dataclass(frozen=True)
class ControlActions:
    run: bool
    reset: bool
    example: bool


def control_bar(key_prefix: str, disabled: bool = False) -> ControlActions:
    """Run / reset / generate-example buttons on one row."""
    c1, c2, c3, _ = st.columns([1.2, 1, 1.5, 3])
    run = c1.button("▶ Ekzekuto", type="primary", key=f"{key_prefix}.btn_run",
                    disabled=disabled, use_container_width=True)
    reset = c2.button("↺ Rivendos", key=f"{key_prefix}.btn_reset",
                      disabled=disabled, use_container_width=True)
    example = c3.button("🎲 Gjenero shembull", key=f"{key_prefix}.btn_example",
                        disabled=disabled, use_container_width=True)
    return ControlActions(run, reset, example)


def format_seconds(seconds: float) -> str:
    if seconds < 1e-3:
        return f"{seconds * 1e6:.0f} µs"
    if seconds < 1:
        return f"{seconds * 1e3:.2f} ms"
    return f"{seconds:.3f} s"


def result_summary(result: SolverResult, stat_labels: dict[str, str] | None = None) -> None:
    """Status badge, message, execution time and every measured statistic.

    ``stat_labels`` maps stat keys to Albanian labels; unknown keys are shown
    with their raw name so no measured value is hidden.
    """
    label, kind = STATUS_LABELS[result.status]
    st.markdown(badge(label, kind), unsafe_allow_html=True)
    if result.message:
        st.caption(result.message)

    stat_labels = stat_labels or {}
    metrics: list[tuple[str, str]] = [("Koha e ekzekutimit", format_seconds(result.elapsed_s))]
    if result.objective is not None:
        metrics.append(("Vlera e objektivit", f"{result.objective:g}"))
    for k, v in result.stats.items():
        metrics.append((stat_labels.get(k, k), f"{v:,}" if isinstance(v, int) else f"{v:.4g}"))

    per_row = 4
    for i in range(0, len(metrics), per_row):
        cols = st.columns(per_row)
        for col, (name, value) in zip(cols, metrics[i:i + per_row]):
            col.metric(name, value)


def trace_viewer(trace: list[TraceStep], truncated: bool = False, key: str = "trace") -> TraceStep | None:
    """Step-by-step viewer. Returns the selected step so the page can draw it."""
    if not trace:
        st.info("Nuk ka hapa të regjistruar për këtë ekzekutim.")
        return None
    if truncated:
        st.caption(f"Shfaqen vetëm {len(trace)} hapat e parë (gjurma është e shkurtuar).")
    selected = trace[0]
    if len(trace) > 1:
        idx = st.slider("Hapi", 0, len(trace) - 1, 0, key=f"{key}.slider")
        selected = trace[idx]
    st.markdown(f"**Hapi {selected.index}** · `{selected.action}` — {selected.description}")
    with st.expander("Të gjithë hapat"):
        st.dataframe(
            pd.DataFrame([{"#": s.index, "Veprimi": s.action, "Përshkrimi": s.description}
                          for s in trace]),
            hide_index=True, use_container_width=True,
        )
    return selected


def not_implemented_notice() -> None:
    st.info(
        "🚧 Ky modul është në zhvillim. Struktura dhe ndërfaqja janë gati; "
        "algoritmi do të implementohet sipas specifikimit të problemit.",
    )
