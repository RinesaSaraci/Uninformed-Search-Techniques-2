"""Module 2 page: party seating encoded as SAT and solved with PySAT."""

from __future__ import annotations

import re

import pandas as pd
import streamlit as st

from ai_solver.common import Status
from ai_solver.sat_seating.cardinality import ENCODING_LABELS, OWN
from ai_solver.sat_seating.diagnostics import diagnose
from ai_solver.sat_seating.encoder import KIND_LABELS
from ai_solver.sat_seating.generator import PRESETS, generate_instance, get_preset
from ai_solver.sat_seating.model import Guest, SeatingInstance, norm_pair, table_summary
from ai_solver.sat_seating.solver import SOLVERS, solve_seating
from ui.components import control_bar, page_header, result_summary, theory_tabs, trace_viewer
from ui.content import sat_text as txt
from ui.registry import get_module
from ui.seating_view import LEGEND, table_svg
from ui.state import ModuleState

MODULE = get_module("sat_seating")
S = ModuleState(MODULE.key)
PAIR_COLS = ["Mysafiri A", "Mysafiri B"]
STAT_LABELS = {
    "variables": "Variabla gjithsej", "primary_vars": "Variabla x(i,t)", "aux_vars": "Variabla ndihmëse",
    "clauses": "Klauzola", "conflicts": "Konflikte", "decisions": "Vendime",
    "propagations": "Propagime", "restarts": "Restart-e",
}
GENDER_MODES = {"bounds": "Me kufij: L ≤ #M ≤ U (më e vogël)", "pb": "PB e përgjithshme: |ΣM − ΣF| ≤ D"}
ID_RE = re.compile(r"#(\d+)")


# ------------------------------------------------------------------ conversions
def frames_from_instance(inst: SeatingInstance) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    guests = pd.DataFrame([{"ID": g.id, "Emri": g.name, "Gjinia": g.gender} for g in inst.guests],
                          columns=["ID", "Emri", "Gjinia"])
    lab = {g.id: g.label for g in inst.guests}

    def pairs(ps):
        return pd.DataFrame([[lab[a], lab[b]] for a, b in sorted(ps)], columns=PAIR_COLS)
    return guests, pairs(inst.incompatible), pairs(inst.together)


def guests_from_frame(df: pd.DataFrame) -> tuple[list[Guest], list[str]]:
    """Rows without an ID (added in the editor) get the next free ids, in row order."""
    warnings, guests = [], []
    used = {int(v) for v in df["ID"].dropna()}
    nxt = max(used, default=0) + 1
    for _, row in df.iterrows():
        name = str(row["Emri"]).strip() if pd.notna(row["Emri"]) else ""
        gender = row["Gjinia"] if row["Gjinia"] in ("M", "F") else None
        if pd.isna(row["ID"]):
            gid, nxt = nxt, nxt + 1
        else:
            gid = int(row["ID"])
        if not name or gender is None:
            warnings.append(f"Rreshti me ID {gid} u injorua (mungon emri ose gjinia).")
            continue
        guests.append(Guest(gid, name, gender))
    return guests, warnings


def pairs_from_frame(df: pd.DataFrame, known: set[int], kind: str) -> tuple[set[tuple[int, int]], list[str]]:
    out, warnings = set(), []
    for _, row in df.iterrows():
        ids = [ID_RE.match(str(v)) for v in row[PAIR_COLS] if pd.notna(v)]
        if len(ids) < 2 or not all(ids):
            if any(pd.notna(v) for v in row[PAIR_COLS]):
                warnings.append(f"Një çift {kind} i paplotë u injorua.")
            continue
        a, b = (int(m.group(1)) for m in ids)
        if a == b:
            warnings.append(f"Çifti {kind} #{a}–#{b} përdor të njëjtin mysafir dy herë – u injorua.")
        elif a not in known or b not in known:
            warnings.append(f"Çifti {kind} #{a}–#{b} i referohet një mysafiri që nuk ekziston – u injorua.")
        else:
            out.add(norm_pair(a, b))
    return out, warnings


# ------------------------------------------------------------------ state
def load_instance(inst: SeatingInstance) -> None:
    """Request loading an instance; applied at the top of the next run (before widgets exist)."""
    S.set("pending", inst)
    st.rerun()


pending = S.get("pending")
if pending is not None:
    g, i, t = frames_from_instance(pending)
    S.set("guests_base", g); S.set("inc_base", i); S.set("tog_base", t)
    S.set("tables", pending.tables); S.set("capacity", pending.capacity); S.set("max_diff", pending.max_diff)
    S.set("ver", S.get("ver", 0) + 1)
    S.set("result", None)
    S.set("pending", None)
if S.get("guests_base") is None:
    g, i, t = frames_from_instance(get_preset("mixed").build())
    S.set("guests_base", g); S.set("inc_base", i); S.set("tog_base", t)
    S.set("tables", 10); S.set("capacity", 10); S.set("max_diff", 3)
ver = S.setdefault("ver", lambda: 0)

# ------------------------------------------------------------------ header & theory
page_header(MODULE, "Të ulen mysafirët në tavolina duke respektuar të gjitha kufizimet, ose të vërtetohet "
                    "që kjo është e pamundur – me kodim në CNF dhe SAT solver.")
theory_tabs(txt.PROBLEM, txt.FORMULATION, txt.ALGORITHM, txt.COMPLEXITY)
st.divider()

# ------------------------------------------------------------------ configuration
st.subheader("1 · Konfigurimi")
c = st.columns(3)
T = int(c[0].number_input("Tavolina (T)", 1, 30, key=S.key("tables")))
C = int(c[1].number_input("Karrige për tavolinë (C)", 1, 30, key=S.key("capacity")))
D = int(c[2].number_input("Diferenca maks. M/F (D)", 0, 30, key=S.key("max_diff")))
c = st.columns([2.2, 1.6, 1.4, 1])
encoding = c[0].selectbox("Enkodimi i kardinalitetit", list(ENCODING_LABELS), format_func=ENCODING_LABELS.get,
                          key=S.key("encoding"))
gender_mode = c[1].selectbox("Kufizimi gjinor", list(GENDER_MODES), format_func=GENDER_MODES.get,
                             key=S.key("gender_mode"))
solver_name = c[2].selectbox("SAT solver", list(SOLVERS), format_func=SOLVERS.get, key=S.key("solver"))
time_limit = c[3].number_input("Kufiri (s)", 1.0, 600.0, 20.0, step=5.0, key=S.key("time_limit"))

with st.expander("🎲 Shembuj dhe gjeneruesi", expanded=False):
    p1, p2 = st.columns([3, 1], vertical_alignment="bottom")
    preset_key = p1.selectbox("Shembuj të gatshëm", [p.key for p in PRESETS],
                              format_func=lambda k: get_preset(k).label, key=S.key("preset"))
    pr = get_preset(preset_key)
    st.caption(f"{pr.note}  ·  Pritet: **{'SAT' if pr.expected_sat else 'UNSAT'}**")
    if p2.button("Ngarko shembullin", width="stretch", key=S.key("load_preset")):
        load_instance(pr.build())
    g = st.columns(5)
    gen_n = g[0].number_input("Mysafirë", 1, 400, T * C, key=S.key("gen_n"))
    gen_m = g[1].number_input("Meshkuj", 0, 400, int(gen_n) // 2, key=S.key("gen_m"))
    gen_inc = g[2].number_input("Të papajtueshëm", 0, 2000, 40, key=S.key("gen_inc"))
    gen_tog = g[3].number_input("Bashkë", 0, 2000, 20, key=S.key("gen_tog"))
    gen_seed = g[4].number_input("Seed", 0, 10**9, 2026, key=S.key("gen_seed"))
    gen_sat = st.checkbox("Garanto që instanca është SAT", True, key=S.key("gen_sat"),
                          help="Çiftet zgjidhen nga një vendosje e fshehtë e vlefshme. Kërkon mysafirë = T × C "
                               "dhe numër meshkujsh brenda kufijve.")

actions = control_bar(MODULE.key)
if actions.reset:
    S.reset()
    st.rerun()
if actions.example:
    try:
        load_instance(generate_instance(int(gen_n), T, C, D, int(min(gen_m, gen_n)), int(gen_inc), int(gen_tog),
                                        int(gen_seed), guarantee_sat=gen_sat))
    except ValueError as e:
        st.error(f"Gjenerimi dështoi: {e}. Hiqni opsionin 'Garanto SAT' ose ndryshoni parametrat.")

# ------------------------------------------------------------------ input editors
st.subheader("2 · Mysafirët dhe çiftet")
tab_g, tab_i, tab_t = st.tabs(["👥 Mysafirët", "🚫 Çifte të papajtueshme", "🤝 Çifte bashkë"])
with tab_g:
    st.caption("Shtoni rresht me **+** në fund të tabelës, fshini duke zgjedhur rreshtin dhe shtypur 🗑. "
               "ID-të e reja caktohen automatikisht.")
    guests_df = st.data_editor(
        S.get("guests_base"), num_rows="dynamic", hide_index=True, width="stretch", height=300,
        key=S.key(f"guests_ed_{ver}"),
        column_config={
            "ID": st.column_config.NumberColumn("ID", disabled=True, width="small"),
            "Emri": st.column_config.TextColumn("Emri", required=True, default="Mysafir i ri"),
            "Gjinia": st.column_config.SelectboxColumn("Gjinia", options=["M", "F"], required=True, default="F"),
        })
guests, warn = guests_from_frame(guests_df)
known = {g.id for g in guests}
labels = [g.label for g in guests]
pair_cfg = {col: st.column_config.SelectboxColumn(col, options=labels, required=True) for col in PAIR_COLS}


def pair_editor(kind_key: str, kind_name: str) -> pd.DataFrame:
    a, b, add = st.columns([2, 2, 1], vertical_alignment="bottom")
    ga = a.selectbox("Mysafiri A", labels, key=S.key(f"{kind_key}_a"), index=None, placeholder="Zgjidh…")
    gb = b.selectbox("Mysafiri B", labels, key=S.key(f"{kind_key}_b"), index=None, placeholder="Zgjidh…")
    clicked = add.button("➕ Shto çiftin", key=S.key(f"{kind_key}_add"), width="stretch")
    df = st.data_editor(S.get(f"{kind_key}_base"), num_rows="dynamic", hide_index=True, width="stretch",
                        height=250, key=S.key(f"{kind_key}_ed_{ver}"), column_config=pair_cfg)
    if clicked:
        if ga and gb and ga != gb:
            S.set(f"pending_add", (kind_key, ga, gb))
        else:
            st.warning(f"Zgjidhni dy mysafirë të ndryshëm për çiftin {kind_name}.")
    return df


with tab_i:
    inc_df = pair_editor("inc", "e papajtueshëm")
with tab_t:
    tog_df = pair_editor("tog", "bashkë")

if S.get("pending_add"):
    kind_key, ga, gb = S.get("pending_add")
    S.set("pending_add", None)
    S.set("guests_base", guests_df)
    S.set("inc_base", inc_df)
    S.set("tog_base", tog_df)
    base = S.get(f"{kind_key}_base")
    S.set(f"{kind_key}_base", pd.concat([base, pd.DataFrame([[ga, gb]], columns=PAIR_COLS)], ignore_index=True))
    S.set("ver", ver + 1)
    st.rerun()

incompatible, w1 = pairs_from_frame(inc_df, known, "i papajtueshëm")
together, w2 = pairs_from_frame(tog_df, known, "bashkë")
both = incompatible & together
for w in warn + w1 + w2 + [f"Çifti #{a}–#{b} është njëkohësisht 'bashkë' dhe 'i papajtueshëm' "
                            "(kontradiktë e drejtpërdrejtë)." for a, b in sorted(both)]:
    st.warning(w)
inst = SeatingInstance(guests, T, C, D, incompatible, together)
lo, hi = inst.men_bounds()
st.caption(f"**{inst.n_guests}** mysafirë ({len(inst.men)} M / {len(inst.women)} F) · {T} tavolina × {C} "
           f"karrige = {T * C} vende · {len(incompatible)} të papajtueshëm · {len(together)} bashkë · "
           f"balanca lejon {lo}–{hi} meshkuj për tavolinë.")

with st.expander("🔎 Analiza paraprake (kushte të nevojshme, të pavarura nga solver-i)"):
    st.caption("Këto kontrolle nuk e zgjidhin problemin: kalimi i tyre nuk garanton SAT. Ato japin vetëm "
               "një shpjegim të menjëhershëm për disa raste UNSAT.")
    for d in diagnose(inst):
        st.markdown(f"{'✅' if d.ok else '❌'} **{d.title}** — {d.detail}")

if actions.run:
    with st.spinner("Enkodimi në CNF dhe zgjidhja me SAT solver…"):
        S.set("result", solve_seating(inst, encoding=encoding, gender_mode=gender_mode, solver_name=solver_name,
                                      time_limit_s=float(time_limit)))
        S.set("result_inst", inst)

# ------------------------------------------------------------------ results
st.subheader("3 · Rezultatet")
result = S.get("result")
r_inst: SeatingInstance | None = S.get("result_inst")
if result is None:
    st.info("Shtypni **▶ Ekzekuto** për të koduar problemin në CNF dhe për ta zgjidhur me SAT solver.")
    st.stop()

if r_inst is not None and (r_inst.guests != inst.guests or r_inst.incompatible != inst.incompatible
                           or r_inst.together != inst.together or (r_inst.tables, r_inst.capacity, r_inst.max_diff)
                           != (inst.tables, inst.capacity, inst.max_diff)):
    st.warning("Inputet kanë ndryshuar pas ekzekutimit të fundit – rezultatet më poshtë i përkasin "
               "instancës së mëparshme. Shtypni **Ekzekuto** përsëri.")

if result.status is Status.FEASIBLE:
    st.success("### ✅ SAT – formula është e kënaqshme")
elif result.status is Status.INFEASIBLE:
    st.error("### ❌ UNSAT – formula nuk është e kënaqshme")
else:
    st.warning("### ⏱ E papërcaktuar – solver-i nuk përfundoi brenda kufirit kohor")
d = result.details
st.markdown(f"Enkodimi: **{ENCODING_LABELS[result.params['encoding']]}** · gjinia: "
            f"**{GENDER_MODES[result.params['gender_mode']]}** · solver: **{SOLVERS[result.params['solver']]}** · "
            f"enkodimi {d['encode_s'] * 1000:.1f} ms · zgjidhja {d['solve_s'] * 1000:.1f} ms")
result_summary(result, STAT_LABELS)

tabs = st.tabs(["🍽️ Vendosja", "✔️ Verifikimi", "🧾 CNF", "⚖️ Krahaso enkodimet", "👣 Hapat"])
with tabs[0]:
    if result.has_solution:
        summary = table_summary(r_inst, result.solution)
        hl = st.multiselect("Thekso mysafirë (p.sh. një çift)", [g.label for g in r_inst.guests],
                            key=S.key("highlight"), max_selections=10)
        hl_ids = {int(ID_RE.match(x).group(1)) for x in hl}
        st.markdown(LEGEND, unsafe_allow_html=True)
        per_row = 5
        for start in range(0, len(summary), per_row):
            cols = st.columns(per_row)
            for col, row in zip(cols, summary[start:start + per_row]):
                col.markdown(table_svg(row["table"], row["guests"], r_inst.capacity, r_inst.max_diff, hl_ids),
                             unsafe_allow_html=True)
        st.markdown("**Statistikat për tavolinë**")
        st.dataframe(pd.DataFrame([{
            "Tavolina": f"T{r['table'] + 1}", "Mysafirë": r["count"], "Meshkuj": r["men"], "Femra": r["women"],
            "|M − F|": r["diff"], "Mysafirët": ", ".join(f"#{g.id} {g.name}" for g in r["guests"]),
        } for r in summary]), hide_index=True, width="stretch")
    elif result.status is Status.INFEASIBLE:
        st.info("Nuk ekziston asnjë vendosje që plotëson njëkohësisht të gjitha kufizimet, prandaj nuk "
                "shfaqet asnjë vendosje.")
        core = d.get("core", [])
        if core:
            st.markdown(f"**Shpjegimi (unsat core{', i minimizuar' if d.get('core_minimized') else ''}):** "
                        f"këto {len(core)} kufizime janë kontradiktore së bashku – heqja e cilitdo prej tyre "
                        + ("e bën nënbashkësinë të kënaqshme." if d.get("core_minimized")
                           else "mund ta bëjë të kënaqshme (minimizimi nuk përfundoi brenda buxhetit)."))
            for kind in KIND_LABELS:
                items = [c for c in core if c["kind"] == kind]
                if items:
                    st.markdown(f"*{KIND_LABELS[kind]}* ({len(items)})")
                    for c in items[:25]:
                        st.markdown(f"- {c['label']}")
                    if len(items) > 25:
                        st.caption(f"… dhe {len(items) - 25} të tjera.")
    else:
        st.info("Nuk ka përfundim nga solver-i. Kontrolloni **Analizën paraprake** më sipër: nëse një kusht "
                "i nevojshëm dështon, instanca është UNSAT me argument numërimi – një rast i tipit "
                "*pigeonhole*, i vështirë eksponencialisht për solver-at CDCL (shih tab-in Algoritmi).")
        for dg in diagnose(r_inst):
            if not dg.ok:
                st.error(f"Vërtetim aritmetik (jo nga solver-i): **{dg.title}** nuk plotësohet. {dg.detail}")

with tabs[1]:
    if result.has_solution:
        checks = d["checks"]
        st.dataframe(pd.DataFrame([{"Kufizimi": c.constraint, "Rezultati": "✅ plotësohet" if c.ok else "❌ shkelet",
                                    "Kontrolle": c.checked, "Detaje": c.detail} for c in checks]),
                     hide_index=True, width="stretch")
        st.caption("Verifikimi bëhet drejtpërdrejt mbi vendosjen (model.verify_seating), pa përdorur CNF-në.")
    else:
        st.info("Verifikimi i kufizimeve bëhet vetëm kur ekziston një vendosje (SAT).")

with tabs[2]:
    enc = d["encoding_obj"]
    st.markdown("**Sa CNF prodhon secili kufizim**")
    st.dataframe(pd.DataFrame([{"Kufizimi": KIND_LABELS[k], "Instanca": v["groups"], "Klauzola": v["clauses"],
                                "Variabla ndihmëse": v["aux_vars"]} for k, v in d["breakdown"].items()]),
                 hide_index=True, width="stretch")
    st.markdown("**Shembuj klauzolash** (x[i,t] = mysafiri i në tavolinën t; aux = variabël ndihmëse e numëruesit)")
    for kind, label in KIND_LABELS.items():
        grp = next((g for g in enc.groups if g.kind == kind), None)
        if grp is None:
            continue
        with st.expander(f"{label} — p.sh. «{grp.label}» ({len(grp.clauses)} klauzola)"):
            st.code("\n".join(enc.clause_str(cl) for cl in grp.clauses[:8])
                    + ("\n…" if len(grp.clauses) > 8 else ""), language=None)
    st.download_button("⬇️ Shkarko CNF (DIMACS)", enc.to_dimacs(), file_name="party_seating.cnf",
                       mime="text/plain", key=S.key("dimacs"))

with tabs[3]:
    st.caption("E njëjta instancë kodohet me çdo enkodim kardinaliteti dhe zgjidhet me të njëjtin solver.")
    if st.button("⚖️ Krahaso enkodimet", key=S.key("btn_cmp")):
        rows = []
        with st.spinner("Duke koduar dhe zgjidhur me çdo enkodim…"):
            for e in ENCODING_LABELS:
                r = solve_seating(inst, encoding=e, gender_mode=gender_mode, solver_name=solver_name,
                                  time_limit_s=float(time_limit), explain_unsat=False)
                rows.append({"Enkodimi": ENCODING_LABELS[e], "Statusi": {"feasible": "SAT", "infeasible": "UNSAT"}
                             .get(r.status.value, "e papërcaktuar"), "Variabla": r.stats["variables"],
                             "Klauzola": r.stats["clauses"], "Enkodimi (ms)": round(r.details["encode_s"] * 1000, 1),
                             "Zgjidhja (ms)": round(r.details["solve_s"] * 1000, 1), "Konflikte": r.stats["conflicts"]})
        S.set("cmp", rows)
    if S.get("cmp"):
        df = pd.DataFrame(S.get("cmp"))
        st.dataframe(df, hide_index=True, width="stretch")
        st.bar_chart(df.set_index("Enkodimi")["Klauzola"], horizontal=True)

with tabs[4]:
    trace_viewer(result.trace, result.trace_truncated, key=S.key("steps"))
