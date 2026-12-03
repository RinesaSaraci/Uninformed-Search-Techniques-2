"""Module 1 page: Blocked N-Queens solved with A* search."""

from __future__ import annotations

import math

import pandas as pd
import streamlit as st

from ai_solver.common import Status
from ai_solver.nqueens import HEURISTICS, Board, astar, find_violations
from ai_solver.nqueens.analysis import (
    check_heuristic, compare_heuristics, exact_cost_to_go, run_benchmark,
)
from ai_solver.nqueens.generator import PRESETS, get_preset, random_board
from ai_solver.nqueens.model import MAX_N, queens_to_asp
from ui.components import control_bar, page_header, result_summary, theory_tabs, trace_viewer
from ui.content import nqueens_text as txt
from ui.nqueens_view import board_svg
from ui.registry import get_module
from ui.state import ModuleState

MODULE = get_module("nqueens")
S = ModuleState(MODULE.key)
STAT_LABELS = {
    "expanded": "Nyje të eksploruara (zgjeruara)",
    "generated": "Nyje të gjeneruara",
    "pruned": "Të krasitura (h = ∞)",
    "max_frontier": "Frontier maksimal",
    "duplicates": "Gjendje të përsëritura",
    "h_evaluations": "Vlerësime të h",
}
EXACT_ANALYSIS_MAX_N = 9
STATUS_SHORT = {Status.FEASIBLE.value: "ka zgjidhje", Status.INFEASIBLE.value: "pa zgjidhje (e vërtetuar)",
                Status.LIMIT_REACHED.value: "kufiri u arrit", Status.OPTIMAL.value: "optimale",
                Status.ERROR.value: "gabim"}


def h_label(key: str) -> str:
    h = HEURISTICS[key]
    return f"{h.code} – {h.name}"


# ------------------------------------------------------------------ state
def set_board(new_board: Board) -> None:
    """Replace the board and invalidate every result computed for the old one."""
    S.set("board", new_board)
    S.set("n_input", new_board.n)
    for name in ("result", "compare", "checks"):
        S.set(name, None)
    st.session_state.pop(S.key("steps.idx"), None)


def on_resize() -> None:
    set_board(S.get("board").resized(int(st.session_state[S.key("n_input")])))


def on_toggle(r: int, c: int) -> None:
    set_board(S.get("board").toggled((r, c)))


def request_board(new_board: Board) -> None:
    """Outside callbacks widgets are already built, so apply the board on the next run."""
    S.set("pending_board", new_board)
    st.rerun()


if S.get("pending_board") is not None:
    set_board(S.get("pending_board"))
    S.set("pending_board", None)
board: Board = S.setdefault("board", lambda: get_preset("asp_example").board)
S.setdefault("n_input", lambda: board.n)


# ------------------------------------------------------------------ header & theory
page_header(MODULE, "Të vendosen N mbretëresha në qeliza të pabllokuara pa u sulmuar njëra-tjetrën, "
                    "ose të vërtetohet që kjo është e pamundur – me kërkimin A*.")
theory_tabs(txt.PROBLEM, txt.FORMULATION, txt.ALGORITHM, txt.COMPLEXITY)
st.divider()

# ------------------------------------------------------------------ configuration
st.subheader("1 · Konfigurimi")
c1, c2, c3, c4 = st.columns([1, 2.2, 1.3, 1.3])
c1.number_input("Madhësia N", 1, MAX_N, key=S.key("n_input"), on_change=on_resize)
heuristic = c2.selectbox("Heuristika", list(HEURISTICS), index=3, format_func=h_label, key=S.key("heuristic"))
max_exp = c3.number_input("Maks. zgjerime", 100, 5_000_000, 500_000, step=10_000, key=S.key("max_exp"))
time_limit = c4.number_input("Kufiri kohor (s)", 1.0, 300.0, 30.0, step=5.0, key=S.key("time_limit"))

with st.expander("🎲 Shembuj dhe gjeneruesi i rastit", expanded=False):
    p1, p2 = st.columns([3, 1], vertical_alignment="bottom")
    preset_key = p1.selectbox("Shembuj të gatshëm", [p.key for p in PRESETS],
                              format_func=lambda k: get_preset(k).label, key=S.key("preset"))
    st.caption(get_preset(preset_key).note)
    if p2.button("Ngarko shembullin", width="stretch", key=S.key("load_preset")):
        request_board(get_preset(preset_key).board)
    g1, g2, g3 = st.columns(3)
    density = g1.slider("Dendësia e bllokimeve", 0.0, 0.6, 0.2, 0.05, key=S.key("density"))
    seed = g2.number_input("Seed", 0, 10**9, 42, key=S.key("seed"))
    ensure = g3.checkbox("Garanto që ka zgjidhje", True, key=S.key("ensure"),
                         help="Gjeneron fillimisht një zgjidhje të fshehtë dhe nuk i bllokon qelizat e saj.")
    st.caption("Butoni **Gjenero shembull** përdor këto parametra (rezultati është i riprodhueshëm me të njëjtin seed).")

actions = control_bar(MODULE.key)
if actions.reset:
    S.reset()
    st.rerun()
if actions.example:
    request_board(random_board(board.n, density, int(seed), ensure_solvable=ensure))
if actions.run:
    with st.spinner("A* po kërkon…"):
        S.set("result", astar(board, heuristic, max_expansions=int(max_exp),
                              time_limit_s=float(time_limit), trace_limit=2000))
    st.session_state.pop(S.key("steps.idx"), None)

board = S.get("board")
result = S.get("result")

# ------------------------------------------------------------------ board editor + view
st.subheader("2 · Tabela")
left, right = st.columns(2, gap="large")
with left:
    st.markdown("**Ndërto tabelën** – kliko një qelizë për ta bllokuar / zhbllokuar.")
    st.markdown(
        f"<style>.st-key-{MODULE.key}-editor button{{min-height:0;min-width:0;padding:.15rem 0;"
        f"font-size:{max(.6, 1.1 - board.n * .03):.2f}rem;line-height:1;border-radius:4px;aspect-ratio:1.25}}"
        f".st-key-{MODULE.key}-editor [data-testid='stElementContainer']{{min-width:0;flex:1 1 0}}</style>",
        unsafe_allow_html=True,
    )
    with st.container(key=f"{MODULE.key}-editor", gap=3):
        for r in range(board.n):
            row = st.container(horizontal=True, gap=3)
            for c in range(board.n):
                blocked = board.is_blocked(r, c)
                row.button("■" if blocked else "·", key=S.key(f"cell_{r}_{c}"),
                           type="primary" if blocked else "secondary",
                           on_click=on_toggle, args=(r, c), width="stretch")
    st.caption(f"{board.n}×{board.n}, {len(board.blocked)} qeliza të bllokuara.")
with right:
    if result is not None and result.has_solution:
        st.markdown("**Zgjidhja finale** (mbretëreshat me të gjelbër)")
        st.markdown(board_svg(board, result.solution, solution=True), unsafe_allow_html=True)
        st.code(queens_to_asp(result.solution), language="prolog", wrap_lines=True)
    else:
        st.markdown("**Pamja e tabelës**")
        st.markdown(board_svg(board), unsafe_allow_html=True)

# ------------------------------------------------------------------ results
st.subheader("3 · Rezultatet")
if result is None:
    st.info("Shtypni **▶ Ekzekuto** për të nisur A* me heuristikën e zgjedhur.")
else:
    st.markdown(f"Heuristika: **{h_label(result.params['heuristic'])}**")
    result_summary(result, STAT_LABELS)
    if result.has_solution:
        violations = find_violations(board, result.solution)
        st.success("Verifikimi i pavarur: zgjidhja respekton të gjitha kufizimet." if not violations
                   else "Verifikimi dështoi: " + "; ".join(violations))

tab_steps, tab_cmp, tab_adm, tab_bench, tab_asp = st.tabs([
    "👣 Hap pas hapi", "⚖️ Krahasimi i heuristikave", "🔬 Analiza e admissibility",
    "🧪 Eksperimente", "📄 Import / Eksport ASP"])

with tab_steps:
    if result is None:
        st.info("Ekzekutoni algoritmin për të parë hapat e kërkimit.")
    else:
        st.caption("Çdo hap është një nyje e nxjerrë nga priority queue. Rreshti portokalli është rreshti që "
                   "zgjerohet; rrathët e gjelbër janë pasardhësit e futur në frontier (numri = h), "
                   "kryqet e kuqe janë pasardhësit e krasitur me h = ∞; qelizat e kuqe të zbehta janë të sulmuara.")
        step = trace_viewer(result.trace, result.trace_truncated, key=S.key("steps"))
        if step is not None:
            d = step.data
            queens = [(r, c) for r, c in enumerate(d["cols"])]
            is_goal = step.action == "goal"
            v1, v2 = st.columns([3, 2])
            with v1:
                st.markdown(board_svg(board, queens, solution=is_goal, show_attacks=not is_goal,
                                      active_row=None if is_goal else len(d["cols"]),
                                      children=d["children"]), unsafe_allow_html=True)
            with v2:
                fmt = lambda x: "∞" if math.isinf(x) else f"{x:g}"
                st.metric("g(n)", d["g"])
                st.metric("h(n)", fmt(d["h"]))
                st.metric("f(n) = g + h", fmt(d["f"]))
                st.metric("Madhësia e frontier-it", d["frontier"])

with tab_cmp:
    st.markdown(txt.HEURISTIC_TABLE)
    st.caption("Të katër heuristikat ekzekutohen mbi të njëjtën tabelë, me të njëjtin buxhet dhe rregull barazimi.")
    if st.button("⚖️ Krahaso të katër heuristikat", key=S.key("btn_compare")):
        with st.spinner("Duke ekzekutuar A* me secilën heuristikë…"):
            S.set("compare", compare_heuristics(board, max_expansions=int(max_exp),
                                                time_limit_s=float(time_limit), trace_limit=0))
    rows = S.get("compare")
    if rows:
        df = pd.DataFrame([{
            "Heuristika": f"{r.heuristic} – {HEURISTICS[r.result.params['heuristic']].name}",
            "Statusi": STATUS_SHORT[r.status], "Të zgjeruara": r.expanded, "Të gjeneruara": r.generated,
            "Të krasitura": r.pruned, "Frontier maks.": r.max_frontier, "Koha (ms)": round(r.time_ms, 3),
        } for r in rows])
        st.dataframe(df, hide_index=True, width="stretch")
        ch1, ch2 = st.columns(2)
        ch1.markdown("**Nyje të zgjeruara**")
        ch1.bar_chart(df.set_index("Heuristika")["Të zgjeruara"], horizontal=True)
        ch2.markdown("**Koha (ms)**")
        ch2.bar_chart(df.set_index("Heuristika")["Koha (ms)"], horizontal=True)
        statuses = {r.status for r in rows}
        if len(statuses - {Status.LIMIT_REACHED.value}) > 1:
            st.error("Heuristikat dhanë përfundime kontradiktore – kjo do të tregonte një gabim.")
        else:
            st.caption("Të gjitha heuristikat që përfunduan arritën në të njëjtin përfundim (ka/nuk ka zgjidhje).")

with tab_adm:
    st.markdown(
        "Për tabela të vogla llogaritet **kostoja e saktë** $h^*(n)$ për *çdo* gjendje të arritshme "
        "(enumerim i plotë) dhe krahasohet me secilën heuristikë: shkeljet e admissibility "
        "($h > h^*$), shkeljet e consistency ($h(n) > 1 + h(n')$) dhe sa rrugë qorre njihen ($h = \\infty$).")
    if board.n > EXACT_ANALYSIS_MAX_N:
        st.warning(f"Analiza e saktë lejohet për N ≤ {EXACT_ANALYSIS_MAX_N} (numri i gjendjeve rritet shumë shpejt).")
    elif st.button("🔬 Verifiko kundrejt h*", key=S.key("btn_check")):
        with st.spinner("Duke numëruar të gjitha gjendjet…"):
            table = exact_cost_to_go(board)
            S.set("checks", [check_heuristic(board, k, table) for k in HEURISTICS])
    checks = S.get("checks")
    if checks:
        st.dataframe(pd.DataFrame([{
            "Heuristika": h_label(c.heuristic),
            "Gjendje": c.states,
            "Rrugë qorre": c.dead_states,
            "Qorre të njohura (h=∞)": f"{c.dead_detected} ({c.dead_detection_rate:.0%})",
            "Shkelje admissibility": c.admissibility_violations,
            "Mbivlerësimi maks.": c.max_overestimate,
            "Shkelje consistency": c.consistency_violations,
            "Krasitje të gabuara": c.false_dead_ends,
        } for c in checks]), hide_index=True, width="stretch")
        for c in checks:
            if c.example_violation:
                cols, hv, hs = c.example_violation
                st.markdown(f"**{HEURISTICS[c.heuristic].code} – kundërshembull:** mbretëreshat në kolonat "
                            f"`{[x + 1 for x in cols]}` (rreshtat 1–{len(cols)}): $h = {hv:g} > h^* = {hs:g}$.")
        st.caption("Shkeljet zero në një instancë nuk janë vërtetim – vërtetimet janë në tab-in Algoritmi. "
                   "Një kundërshembull i vetëm mjafton për të treguar që një heuristikë nuk është admissible.")

with tab_bench:
    st.markdown("Suitë fikse dhe e riprodhueshme instancash (shembujt e gatshëm, tabela bosh 6–12, "
                "tabela të rastit me seed). Çdo instancë zgjidhet me të katër heuristikat "
                "(buxhet: 200 000 zgjerime / 15 s për ekzekutim).")
    if st.button("🧪 Ekzekuto suitën eksperimentale", key=S.key("btn_bench")):
        with st.spinner("Duke ekzekutuar eksperimentet (mund të zgjasë disa sekonda)…"):
            S.set("bench", run_benchmark())
    bench = S.get("bench")
    if bench:
        df = pd.DataFrame([{"Instanca": r.instance, "N": r.n, "Bllokime": r.blocked, "H": r.heuristic,
                            "Statusi": r.status, "Zgjeruara": r.expanded, "Koha (ms)": r.time_ms}
                           for r in bench])
        st.markdown("**Nyje të zgjeruara**")
        st.dataframe(df.pivot_table(index=["Instanca", "N", "Bllokime"], columns="H", values="Zgjeruara",
                                    sort=False).astype(int), width="stretch")
        st.markdown("**Koha (ms)**")
        st.dataframe(df.pivot_table(index="Instanca", columns="H", values="Koha (ms)", sort=False).round(2),
                     width="stretch")
        df["Statusi"] = df["Statusi"].map(STATUS_SHORT)
        summary = df.groupby("H").agg(
            Zgjidhur=("Statusi", lambda s: int((s != STATUS_SHORT[Status.LIMIT_REACHED.value]).sum())),
            Zgjeruara_gjithsej=("Zgjeruara", "sum"), Koha_gjithsej_ms=("Koha (ms)", "sum"))
        st.markdown("**Përmbledhje**")
        st.dataframe(summary.round(1), width="stretch")
        best = df.loc[df.groupby("Instanca", sort=False)["Zgjeruara"].idxmin(), "H"].value_counts()
        st.caption("Sa herë secila heuristikë kishte më pak zgjerime: " +
                   ", ".join(f"{k}: {v}" for k, v in best.items()))

with tab_asp:
    st.markdown("**Instanca aktuale në formatin ASP**")
    st.code(board.to_asp(), language="prolog", wrap_lines=True)
    text = st.text_area("Ngjit një instancë ASP (`num(i).` dhe `block(i,j).`)", key=S.key("asp_in"), height=100)
    if st.button("Importo", key=S.key("btn_import")):
        try:
            imported = Board.from_asp(text)
        except ValueError as e:
            st.error(f"Inputi nuk është i vlefshëm: {e}")
        else:
            request_board(imported)
