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
                    disabled=disabled, width="stretch")
    reset = c2.button("↺ Rivendos", key=f"{key_prefix}.btn_reset",
                      disabled=disabled, width="stretch")
    example = c3.button("🎲 Gjenero shembull", key=f"{key_prefix}.btn_example",
                        disabled=disabled, width="stretch")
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


def step_navigator(n_steps: int, key: str) -> int:
    """First / previous / slider / next / last controls. Returns the current index."""
    idx_key = f"{key}.idx"
    last = max(n_steps - 1, 0)
    st.session_state[idx_key] = min(max(int(st.session_state.get(idx_key, 0)), 0), last)
    if n_steps <= 1:
        return 0

    def go(i: int) -> None:
        st.session_state[idx_key] = min(max(i, 0), last)

    cur = st.session_state[idx_key]
    c = st.columns([1, 1, 8, 1, 1], vertical_alignment="center")
    c[0].button("⏮", key=f"{key}.first", on_click=go, args=(0,), disabled=cur == 0,
                help="Hapi i parë", width="stretch")
    c[1].button("◀", key=f"{key}.prev", on_click=go, args=(cur - 1,), disabled=cur == 0,
                help="Hapi paraprak", width="stretch")
    c[2].slider("Hapi", 0, last, key=idx_key, label_visibility="collapsed")
    c[3].button("▶", key=f"{key}.next", on_click=go, args=(cur + 1,), disabled=cur == last,
                help="Hapi pasues", width="stretch")
    c[4].button("⏭", key=f"{key}.last", on_click=go, args=(last,), disabled=cur == last,
                help="Hapi i fundit", width="stretch")
    return st.session_state[idx_key]


def trace_viewer(trace: list[TraceStep], truncated: bool = False, key: str = "trace") -> TraceStep | None:
    """Step-by-step viewer. Returns the selected step so the page can draw it."""
    if not trace:
        st.info("Nuk ka hapa të regjistruar për këtë ekzekutim.")
        return None
    if truncated:
        st.caption(f"Shfaqen vetëm {len(trace)} hapat e parë (gjurma është e shkurtuar).")
    selected = trace[step_navigator(len(trace), key)]
    st.markdown(f"**Hapi {selected.index} / {len(trace) - 1}** · `{selected.action}` — {selected.description}")
    with st.expander("Të gjithë hapat"):
        st.dataframe(
            pd.DataFrame([{"#": s.index, "Veprimi": s.action, "Përshkrimi": s.description}
                          for s in trace]),
            hide_index=True, width="stretch",
        )
    return selected


def not_implemented_notice() -> None:
    st.info(
        "🚧 Ky modul është në zhvillim. Struktura dhe ndërfaqja janë gati; "
        "algoritmi do të implementohet sipas specifikimit të problemit.",
    )
