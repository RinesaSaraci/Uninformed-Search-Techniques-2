"""Module 3 page: Killer Sudoku solved as a CSP."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ai_solver.common import Status
from ai_solver.killer_sudoku import COMPARISON_CONFIGS, Cage, CSPConfig, KillerPuzzle, solve, validate
from ai_solver.killer_sudoku.csp import INFERENCES, VALUE_ORDERS, VAR_ORDERS
from ai_solver.killer_sudoku.examples import EXAMPLES, get_example
from ai_solver.killer_sudoku.generator import generate
from ai_solver.killer_sudoku.model import bits, max_sum, min_sum, name
from ui.components import control_bar, page_header, result_summary, theory_tabs, trace_viewer
from ui.content import killer_text as txt
from ui.killer_view import board_svg, domain_text
from ui.registry import get_module
from ui.state import ModuleState

MODULE = get_module("killer_sudoku")
S = ModuleState(MODULE.key)
STAT_LABELS = {
    "variables": "Variabla", "givens": "Numra fillestarë", "constraints": "Kufizime (globale)",
    "binary_constraints": "Kufizime (forma binare)", "assignments": "Vendime (assignments)",
    "backtracks": "Backtracking", "eliminations": "Vlera të eliminuara (kërkim)",
    "root_eliminations": "Vlera të eliminuara (fillim)", "nodes": "Nyje të kërkimit",
    "consistency_checks": "Kontrolle konsistence", "rejected_values": "Vlera të refuzuara",
    "wipeouts": "Domene të zbrazura", "cage_gac_calls": "Thirrje GAC kafazi",
}
COLS = [str(c) for c in range(1, 10)]


# ------------------------------------------------------------------ state helpers
def givens_frame(givens: dict[int, int]) -> pd.DataFrame:
    data = [[givens.get(9 * r + c) for c in range(9)] for r in range(9)]
    return pd.DataFrame(data, columns=COLS, index=[str(r) for r in range(1, 10)], dtype="Int64")


def load_puzzle(p: KillerPuzzle) -> None:
    S.set("cages", list(p.cages))
    S.set("givens_base", givens_frame(p.givens))
    S.set("sel", set())
    S.set("ver", S.get("ver", 0) + 1)
    for k in ("result", "cmp", "last_gen"):
        S.set(k, None)
    st.session_state.pop(S.key("steps.idx"), None)


if S.get("cages") is None:
    load_puzzle(get_example("medium").puzzle)
ver = S.get("ver", 0)
# The seed widget can only be changed before it is created: apply the seed prepared by the last generation.
if S.get("pending_seed") is not None:
    S.set("gen_seed", S.get("pending_seed"))
    S.set("pending_seed", None)
S.setdefault("gen_seed", lambda: 7)


def toggle_sel(i: int) -> None:
    sel = set(S.get("sel"))
    sel ^= {i}
    S.set("sel", sel)


def clear_sel() -> None:
    S.set("sel", set())


# ------------------------------------------------------------------ header & theory
page_header(MODULE, "Të plotësohet rrjeta 9×9 sipas rregullave të Sudoku-s dhe shumave të kafazeve, ose të "
                    "vërtetohet që kjo është e pamundur – me backtracking dhe teknika CSP.")
theory_tabs(txt.PROBLEM, txt.FORMULATION, txt.ALGORITHM, txt.COMPLEXITY)
st.divider()

# ------------------------------------------------------------------ configuration
st.subheader("1 · Konfigurimi i zgjidhësit")
c = st.columns(3)
var_order = c[0].selectbox("Zgjedhja e variablës", list(VAR_ORDERS), index=3, format_func=VAR_ORDERS.get,
                           key=S.key("var_order"))
value_order = c[1].selectbox("Renditja e vlerave", list(VALUE_ORDERS), index=1, format_func=VALUE_ORDERS.get,
                             key=S.key("value_order"))
inference = c[2].selectbox("Inferenca", list(INFERENCES), index=2, format_func=INFERENCES.get,
                           key=S.key("inference"))
c = st.columns(4)
check_unique = c[0].checkbox("Kontrollo unicitetin", True, key=S.key("unique"),
                             help="Kërkimi vazhdon pas zgjidhjes së parë për të vërtetuar që nuk ka të dytë.")
max_nodes = c[1].number_input("Maks. nyje", 1_000, 10_000_000, 1_000_000, step=50_000, key=S.key("max_nodes"))
time_limit = c[2].number_input("Kufiri kohor (s)", 1.0, 300.0, 30.0, step=5.0, key=S.key("time_limit"))
trace_limit = c[3].number_input("Hapa të regjistruar", 0, 20_000, 3000, step=500, key=S.key("trace_limit"))

with st.expander("🎲 Shembuj dhe gjeneruesi", expanded=False):
    p1, p2 = st.columns([3, 1], vertical_alignment="bottom")
    ex_key = p1.selectbox("Konfigurime shembull", [e.key for e in EXAMPLES],
                          format_func=lambda k: get_example(k).label, key=S.key("example"))
    ex = get_example(ex_key)
    st.caption(ex.note)
    if p2.button("Ngarko shembullin", width="stretch", key=S.key("load_example")):
        load_puzzle(ex.puzzle)
        st.rerun()
    g1, g2 = st.columns(2)
    gen_seed = g1.number_input("Seed", 0, 10**9, key=S.key("gen_seed"),
                               help="I njëjti seed jep gjithmonë të njëjtin puzzle. Pas çdo gjenerimi seed-i "
                                    "rritet automatikisht, kështu që çdo klikim jep një puzzle të ri.")
    gen_cage = g2.slider("Madhësia tipike e kafazit (k)", 2, 6, 4, key=S.key("gen_cage"),
                         help="Shumica e kafazeve kanë 1 deri në k qeliza; rreth 10% e tyre lejohen të kenë k + 1 "
                              "qeliza, që të ketë edhe kafaze më të mëdhenj. Kafazet janë gjithmonë të lidhur dhe "
                              "pa shifra të përsëritura.")
    st.caption("**🎲 Gjenero shembull** krijon një rrjetë të rastësishme të vlefshme, e ndan në kafaze dhe shton "
               "numra fillestarë vetëm aq sa nevojitet që zgjidhësi të vërtetojë se zgjidhja është unike.")

actions = control_bar(MODULE.key)
if actions.reset:
    S.reset()
    st.rerun()
if actions.example:
    with st.spinner("Duke gjeneruar dhe verifikuar unicitetin…"):
        try:
            generated, _ = generate(int(gen_seed), max_cage=int(gen_cage))
        except RuntimeError as e:
            st.error(f"Gjenerimi dështoi për seed {int(gen_seed)}: {e}. Provoni një seed tjetër.")
            S.set("pending_seed", int(gen_seed) + 1)
        else:
            load_puzzle(generated)
            S.set("last_gen", {"seed": int(gen_seed), "k": int(gen_cage), "cages": len(generated.cages),
                               "givens": len(generated.givens),
                               "largest": max(len(c.cells) for c in generated.cages)})
            S.set("pending_seed", int(gen_seed) + 1)
            st.rerun()
last_gen = S.get("last_gen")
if last_gen:
    st.success(f"Puzzle i gjeneruar me **seed {last_gen['seed']}** (k = {last_gen['k']}): {last_gen['cages']} kafaze "
               f"(më i madhi me {last_gen['largest']} qeliza), "
               f"{last_gen['givens']} {'numër fillestar' if last_gen['givens'] == 1 else 'numra fillestarë'}. "
               f"Zgjidhja unike "
               f"u vërtetua me kërkim të plotë. Gjenerimi i radhës do të përdorë seed {last_gen['seed'] + 1}.")

# ------------------------------------------------------------------ board editors
st.subheader("2 · Tabela")
cages: list[Cage] = S.get("cages")
owner = KillerPuzzle(cages).cage_of()
sel: set[int] = S.get("sel")
left, right = st.columns([1.1, 1], gap="large")
with left:
    tab_cage, tab_giv, tab_txt = st.tabs(["🧩 Kafazet", "🔢 Numrat fillestarë", "📄 Tekst"])
with tab_giv:
    st.caption("Shkruani numrat 1–9 në qeliza; lini bosh qelizat pa numër fillestar.")
    giv_df = st.data_editor(S.get("givens_base"), key=S.key(f"givens_ed_{ver}"), width="stretch",
                            column_config={col: st.column_config.NumberColumn(col, min_value=1, max_value=9, step=1)
                                           for col in COLS})
    givens = {9 * r + c: int(giv_df.iat[r, c]) for r in range(9) for c in range(9)
              if pd.notna(giv_df.iat[r, c]) and 1 <= int(giv_df.iat[r, c]) <= 9}
puzzle = KillerPuzzle(list(cages), givens)

with tab_cage:
    st.caption("Klikoni qelizat për t'i zgjedhur, vendosni shumën dhe shtypni **Shto kafazin**. "
               "Qelizat me etiketë **Kn** i përkasin tashmë kafazit n.")
    st.markdown(
        f"<style>.st-key-{MODULE.key}-grid button{{min-height:0;min-width:0;padding:.1rem 0;font-size:.72rem;"
        f"line-height:1;aspect-ratio:1.15;border-radius:4px}}"
        f".st-key-{MODULE.key}-grid [data-testid='stElementContainer']{{min-width:0;flex:1 1 0}}</style>",
        unsafe_allow_html=True)
    with st.container(key=f"{MODULE.key}-grid", gap=2):
        for r in range(9):
            row = st.container(horizontal=True, gap=2)
            for c in range(9):
                i = 9 * r + c
                k = owner[i]
                row.button(f"K{k + 1}" if k is not None else ("✓" if i in sel else "·"),
                           key=S.key(f"cell_{i}"), disabled=k is not None,
                           type="primary" if i in sel else "secondary",
                           on_click=toggle_sel, args=(i,), width="stretch")
    a, b, cbtn, d = st.columns([1.2, 1.3, 1.2, 1.2], vertical_alignment="bottom")
    n_sel = len(sel)
    lo, hi = (min_sum(n_sel), max_sum(n_sel)) if 0 < n_sel <= 9 else (1, 45)
    total = a.number_input("Shuma", 1, 45, max(lo, min(hi, 10)), key=S.key("cage_sum"))
    b.caption(f"{n_sel} qeliza të zgjedhura" + (f" · shuma e mundshme {lo}–{hi}" if 0 < n_sel <= 9 else ""))
    if cbtn.button("➕ Shto kafazin", key=S.key("add_cage"), width="stretch", disabled=not sel):
        S.set("cages", cages + [Cage(tuple(sorted(sel)), int(total))])
        S.set("sel", set())
        S.set("result", None)
        st.rerun()
    d.button("Pastro zgjedhjen", key=S.key("clear_sel"), on_click=clear_sel, width="stretch", disabled=not sel)
    if cages:
        with st.expander(f"Lista e kafazeve ({len(cages)})"):
            st.dataframe(pd.DataFrame([{"Kafazi": f"K{k + 1}", "Shuma": cg.total, "Qeliza": len(cg.cells),
                                        "Pozicioni": " ".join(name(i) for i in cg.cells)}
                                       for k, cg in enumerate(cages)]), hide_index=True, width="stretch", height=220)
            del_sel = st.multiselect("Kafazet për t'u fshirë", [f"K{k + 1}" for k in range(len(cages))],
                                     key=S.key("del_sel"))
            x1, x2 = st.columns(2)
            if x1.button("🗑 Fshi të zgjedhurit", key=S.key("del_btn"), disabled=not del_sel, width="stretch"):
                drop = {int(x[1:]) - 1 for x in del_sel}
                S.set("cages", [cg for k, cg in enumerate(cages) if k not in drop])
                S.set("result", None)
                st.session_state.pop(S.key("del_sel"), None)
                st.rerun()
            if x2.button("🗑 Fshi të gjitha kafazet", key=S.key("del_all"), width="stretch"):
                S.set("cages", [])
                S.set("result", None)
                st.rerun()

with tab_txt:
    st.caption("Format: një kafaz për rresht – `shuma: R1C1 R1C2 …` (rreshti/kolona 1–9). Numrat fillestarë: "
               "81 karaktere, `.` për qelizë bosh.")
    cages_in = st.text_area("Kafazet", puzzle.cages_text(), height=180, key=S.key(f"cages_txt_{ver}"))
    givens_in = st.text_area("Numrat fillestarë", puzzle.givens_text(), height=70, key=S.key(f"givens_txt_{ver}"))
    if st.button("Importo tekstin", key=S.key("import")):
        try:
            imported = KillerPuzzle.from_text(cages_in, givens_in)
        except ValueError as e:
            st.error(f"Teksti nuk është i vlefshëm: {e}")
        else:
            load_puzzle(imported)
            st.rerun()

result = S.get("result")
with right:
    issues = validate(puzzle)
    show_solution = result is not None and result.has_solution and S.get("result_puzzle") == (
        puzzle.cages_text(), puzzle.givens_text())
    if show_solution:
        st.markdown("**Zgjidhja finale** (numrat fillestarë me të zezë, të gjeturit me blu)")
        st.markdown(board_svg(puzzle, result.solution), unsafe_allow_html=True)
    else:
        st.markdown("**Puzzle-i aktual**")
        st.markdown(board_svg(puzzle, [puzzle.givens.get(i, 0) for i in range(81)], selected=sel,
                              cage_numbers=True), unsafe_allow_html=True)
    counts = puzzle.count_constraints()
    st.caption(f"81 variabla · {len(puzzle.givens)} numra fillestarë · {len(puzzle.cages)} kafaze · "
               f"{counts['global_total']} kufizime globale ({counts['alldiff_units']} AllDifferent njësish, "
               f"{counts['cage_sum']} shuma, {counts['cage_alldiff']} AllDifferent kafazesh) · "
               f"{counts['binary_neq']} mosbarazime binare.")
    for it in issues:
        {"error": st.error, "unsat": st.error, "warning": st.warning}[it.level](
            ("Konfigurim i pavlefshëm: " if it.level == "error" else
             "Pa zgjidhje (kontroll paraprak): " if it.level == "unsat" else "") + it.message)

if actions.run:
    cfg = CSPConfig(var_order, value_order, inference)
    with st.spinner(f"Zgjidhësi CSP ({cfg.label}) po kërkon…"):
        S.set("result", solve(puzzle, cfg, max_solutions=2 if check_unique else 1, max_nodes=int(max_nodes),
                              time_limit_s=float(time_limit), trace_limit=int(trace_limit)))
        S.set("result_puzzle", (puzzle.cages_text(), puzzle.givens_text()))
        S.set("result_puzzle_obj", puzzle)
    st.session_state.pop(S.key("steps.idx"), None)
    st.rerun()

# ------------------------------------------------------------------ results
st.subheader("3 · Rezultatet")
if result is None:
    st.info("Shtypni **▶ Ekzekuto** për të nisur zgjidhësin CSP me konfigurimin e zgjedhur.")
    st.stop()
if S.get("result_puzzle") != (puzzle.cages_text(), puzzle.givens_text()):
    st.warning("Tabela ka ndryshuar pas ekzekutimit të fundit – rezultatet i përkasin konfigurimit të mëparshëm.")
st.markdown(f"Konfigurimi: **{result.params['config']}**")
if result.status is Status.INFEASIBLE:
    st.error("Nuk ekziston zgjidhje për këtë konfigurim – nuk shfaqet asnjë rrjetë.")
result_summary(result, STAT_LABELS)

tab_steps, tab_ver, tab_cmp = st.tabs(["👣 Hap pas hapi", "✔️ Verifikimi", "⚖️ Krahasimi i strategjive"])
with tab_steps:
    st.caption("Ngjyrat: e verdhë = qeliza e zgjedhur; e gjelbër = vlera e provuar; e kuqe = domen bosh ose "
               "backtracking. Shifrat e vogla gri janë domeni aktual; ato të kuqe të vizuara u eliminuan në këtë hap.")
    step = trace_viewer(result.trace, result.trace_truncated, key=S.key("steps"))
    if step is not None:
        d = step.data
        rp = S.get("result_puzzle_obj") or puzzle
        v1, v2 = st.columns([3, 2])
        with v1:
            st.markdown(board_svg(rp, d.get("grid"), domains=d.get("dom"), focus=d.get("cell"),
                                  focus_kind=step.action, removed=d.get("removed", [])), unsafe_allow_html=True)
        with v2:
            cell = d.get("cell")
            if cell is not None:
                st.metric("Qeliza", name(cell))
                if step.action == "select":
                    st.markdown(f"**Domeni aktual:** {d['domain']}")
                else:
                    st.markdown(f"**Vlera e provuar:** {d.get('value')}")
                    st.markdown(f"**Domeni pas hapit:** {domain_text(d['dom'][cell])}")
            removed = d.get("removed", [])
            if removed:
                per_cell: dict[int, list[int]] = {}
                for j, w in removed:
                    per_cell.setdefault(j, []).append(w)
                st.markdown(f"**Vlera të eliminuara ({len(removed)}):**")
                st.markdown("  \n".join(f"{name(j)}: ~~{', '.join(map(str, sorted(ws)))}~~"
                                        for j, ws in list(per_cell.items())[:12])
                            + ("  \n…" if len(per_cell) > 12 else ""))
                if d.get("reasons"):
                    st.caption("Arsyet: " + "; ".join(d["reasons"]))
            if step.action == "backtrack":
                st.error("Backtracking: vlera hiqet dhe domenet rikthehen në gjendjen e mëparshme.")
            if step.action == "solution":
                st.success("U arrit zgjidhja: çdo qelizë ka vlerë dhe çdo kufizim plotësohet.")

with tab_ver:
    if result.has_solution:
        st.dataframe(pd.DataFrame([{"Rregulli": r, "Rezultati": "✅" if ok else "❌", "Detaje": det}
                                   for r, ok, det in result.details["checks"]]), hide_index=True, width="stretch")
        unique = result.details.get("unique")
        st.markdown({True: "✅ **Zgjidhja është unike** (kërkimi i plotë nuk gjeti zgjidhje të dytë).",
                     False: "⚠️ **Puzzle-i ka më shumë se një zgjidhje** – shfaqet e para e gjetur.",
                     None: "ℹ️ Uniciteti nuk u kontrollua ose kërkimi u ndal para se ta vërtetonte."}[unique])
        st.caption("Verifikimi bëhet mbi rrjetën përfundimtare (model.verify_solution), i pavarur nga zgjidhësi.")
    else:
        st.info("Verifikimi i rregullave bëhet kur ekziston një zgjidhje.")

with tab_cmp:
    st.caption("I njëjti puzzle zgjidhet me 7 konfigurime, me të njëjtin buxhet. Zgjidhja e parë (pa kontroll "
               "uniciteti), pa regjistrim hapash, që koha të krahasohet drejt.")
    cc1, cc2 = st.columns(2)
    cmp_nodes = cc1.number_input("Buxheti: maks. nyje", 1_000, 5_000_000, 200_000, step=50_000, key=S.key("cmp_nodes"))
    cmp_time = cc2.number_input("Buxheti: sekonda për konfigurim", 1.0, 120.0, 15.0, step=5.0, key=S.key("cmp_time"))
    if st.button("⚖️ Krahaso strategjitë", key=S.key("btn_cmp")):
        rows = []
        bar = st.progress(0.0)
        for n, (label, cfg) in enumerate(COMPARISON_CONFIGS.items()):
            r = solve(puzzle, cfg, max_nodes=int(cmp_nodes), time_limit_s=float(cmp_time), trace_limit=0)
            rows.append({"Konfigurimi": label,
                         "Statusi": {"feasible": "zgjidhje", "infeasible": "pa zgjidhje",
                                     "limit": "kufiri u arrit", "error": "gabim"}[r.status.value],
                         "Nyje": r.stats.get("nodes", 0), "Vendime": r.stats.get("assignments", 0),
                         "Backtracking": r.stats.get("backtracks", 0),
                         "Eliminime": r.stats.get("eliminations", 0) + r.stats.get("root_eliminations", 0),
                         "Koha (ms)": round(r.elapsed_s * 1000, 1)})
            bar.progress((n + 1) / len(COMPARISON_CONFIGS))
        S.set("cmp", rows)
    if S.get("cmp"):
        df = pd.DataFrame(S.get("cmp"))
        st.dataframe(df, hide_index=True, width="stretch")
        g1, g2 = st.columns(2)
        g1.markdown("**Vendime (assignments)**")
        g1.bar_chart(df.set_index("Konfigurimi")["Vendime"], horizontal=True)
        g2.markdown("**Koha (ms)**")
        g2.bar_chart(df.set_index("Konfigurimi")["Koha (ms)"], horizontal=True)
        st.caption("Kur një konfigurim arrin kufirin, numrat e tij janë kufi i poshtëm i punës së nevojshme.")
