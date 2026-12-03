"""Module 4 page: SpOC-3 Torso Decompositions with metaheuristics."""

from __future__ import annotations

import time

import pandas as pd
import streamlit as st

from ai_solver.common import make_rng
from ai_solver.torso.construct import CONSTRUCTIONS, initial_permutation
from ai_solver.torso.experiments import convergence, run_comparison, summarize
from ai_solver.torso.instances import INSTANCES, README_EXAMPLE_VECTOR, get_info, load_instance
from ai_solver.torso.metaheuristics import ALGORITHMS, DEFAULT_PARAMS, optimize
from ai_solver.torso.model import (
    MAX_TW, PROBLEM_IDS, Graph, best_subset, eliminate, evaluate_submission, parse_gr, parse_submission,
    submission_json,
)
from ui.components import control_bar, page_header, result_summary, theory_tabs
from ui.content import torso_text as txt
from ui.registry import get_module
from ui.state import ModuleState
from ui.torso_view import (
    ALGO_SHORT, arc_diagram_svg, comparison_convergence_chart, convergence_chart, degree_profile_chart,
    hv_box_chart, pareto_chart,
)

MODULE = get_module("torso")
S = ModuleState(MODULE.key)
STAT_LABELS = {
    "evaluations": "Vlerësime", "iterations": "Iteracione", "valid_evaluations": "Zgjidhje të vlefshme (≤ 500)",
    "capped_evaluations": "Të penalizuara (> 500 → 501)", "archive_points": "Pika në arkiv",
    "submission_vectors": "Vektorë në dorëzim", "accepted": "Lëvizje të pranuara",
    "accepted_worse": "Përkeqësime të pranuara", "restarts": "Rinisje", "aspirations": "Aspirata",
    "worsening_moves": "Lëvizje përkeqësuese", "crossovers": "Kryqëzime", "mutations": "Mutacione",
}
SUGGESTED_EVALS = {"readme": 300, "easy": 600, "medium": 150, "hard": 40}


@st.cache_resource(show_spinner="Duke ngarkuar grafin…")
def official_graph(key: str) -> Graph:
    return load_instance(key)


def current_graph() -> tuple[Graph, str, str | None]:
    """(graph, label, official problem id or None)."""
    key = S.get("instance", "easy")
    if key == "upload":
        g = S.get("upload_graph")
        return g, f"I ngarkuar: {g.name}", None
    info = get_info(key)
    return official_graph(key), info.label, info.problem_id


# ------------------------------------------------------------------ header & theory
page_header(MODULE, "Të gjenden kompromiset më të mira ndërmjet madhësisë së torso-s dhe gjerësisë së saj "
                    "(fronti Pareto, i vlerësuar me hypervolume) – me metaheuristika mbi permutacione.")
theory_tabs(txt.PROBLEM, txt.FORMULATION, txt.ALGORITHM, txt.COMPLEXITY)
st.divider()

# ------------------------------------------------------------------ 1. instance
st.subheader("1 · Instanca")
keys = [i.key for i in INSTANCES] + (["upload"] if S.get("upload_graph") is not None else [])
c1, c2 = st.columns([2, 1.3], vertical_alignment="bottom")
inst_key = c1.selectbox("Instanca e sfidës", keys, index=keys.index(S.get("instance", "easy")),
                        format_func=lambda k: "Graf i ngarkuar nga përdoruesi" if k == "upload" else get_info(k).label)
if inst_key != S.get("instance", "easy"):
    S.set("instance", inst_key)
    for k in ("init", "result", "cmp"):
        S.set(k, None)
    st.rerun()
with c2.popover("📤 Ngarko graf (.gr)", width="stretch"):
    up = st.file_uploader("Skedar në formatin zyrtar: një brinjë 'u v' për rresht", type=["gr", "txt"],
                          key=S.key("uploader"))
    if up is not None and st.button("Përdor këtë graf", key=S.key("use_upload")):
        try:
            g_up = parse_gr(up.getvalue().decode("utf-8"), up.name)
        except (ValueError, UnicodeDecodeError) as e:
            st.error(f"Skedari nuk është i vlefshëm: {e}")
        else:
            S.set("upload_graph", g_up)
            S.set("instance", "upload")
            for k in ("init", "result", "cmp"):
                S.set(k, None)
            st.rerun()

g, g_label, problem_id = current_graph()
if inst_key != "upload":
    st.caption(get_info(inst_key).source)
m = st.columns(4)
m[0].metric("Nyje (n)", f"{g.n:,}")
m[1].metric("Brinjë (m)", f"{g.m:,}")
m[2].metric("Shkalla maksimale", g.max_degree())
m[3].metric("I lidhur", "po" if g.is_connected() else "jo")
if not g.is_connected():
    st.warning("Specifikimi zyrtar garanton grafe të lidhur; ky graf nuk është i lidhur (vlerësimi funksionon njësoj).")

# ------------------------------------------------------------------ 2. configuration
st.subheader("2 · Zgjidhja fillestare dhe algoritmi")
c = st.columns([1.5, 1.6, 1, 1, 1])
init_method = c[0].selectbox("Zgjidhja fillestare", list(CONSTRUCTIONS), format_func=CONSTRUCTIONS.get,
                             key=S.key("init_method"))
algorithm = c[1].selectbox("Algoritmi", list(ALGORITHMS), index=1, format_func=ALGORITHMS.get,
                           key=S.key("algorithm"))
max_evals = int(c[2].number_input("Vlerësime (buxheti)", 10, 200_000, SUGGESTED_EVALS.get(inst_key, 300), step=10,
                                  key=S.key(f"max_evals_{inst_key}")))
time_limit = float(c[3].number_input("Kufiri kohor (s)", 1.0, 3600.0, 120.0, step=10.0, key=S.key("time_limit")))
seed = int(c[4].number_input("Seed", 0, 10**9, 1, key=S.key("seed")))

with st.expander("⚙️ Parametrat e algoritmit dhe operatorët e fqinjësisë"):
    st.markdown("**Peshat e operatorëve** (probabiliteti i zgjedhjes ∝ pesha)")
    oc = st.columns(5)
    ops = {name: oc[k].number_input(name, 0.0, 10.0, float(DEFAULT_PARAMS["common"]["operators"][name]), 0.25,
                                    key=S.key(f"op_{name}"))
           for k, name in enumerate(("swap", "insert", "reverse", "guided"))}
    max_seg = int(oc[4].number_input("Segmenti maks. (reverse)", 2, 500, 30, key=S.key("max_seg")))
    tie_break = st.checkbox("Tie-break leksikografik (Σd² në pllaja; nuk ndikon në HV)", True, key=S.key("tie"))
    st.markdown(f"**{ALGORITHMS[algorithm]}**")
    P = dict(DEFAULT_PARAMS[algorithm])
    pc = st.columns(4)
    if algorithm == "hill_climbing":
        P["accept_equal"] = pc[0].checkbox("Prano lëvizje të barabarta", P["accept_equal"], key=S.key("hc_eq"))
        P["patience"] = int(pc[1].number_input("Durimi (rinisje pas)", 0, 10_000, P["patience"], key=S.key("hc_pat")))
        P["restart_strength"] = int(pc[2].number_input("Forca e rinisjes", 1, 200, P["restart_strength"],
                                                       key=S.key("hc_rs")))
    elif algorithm == "simulated_annealing":
        P["p0"] = pc[0].slider("p₀ (pranimi fillestar)", 0.05, 0.95, P["p0"], key=S.key("sa_p0"))
        P["final_ratio"] = 10 ** pc[1].slider("log₁₀(T_f / T₀)", -6.0, -0.5, -3.0, 0.5, key=S.key("sa_fr"))
        P["calibration_samples"] = int(pc[2].number_input("Mostra kalibrimi", 1, 500, P["calibration_samples"],
                                                          key=S.key("sa_cal")))
    elif algorithm == "tabu_search":
        P["candidates"] = int(pc[0].number_input("Kandidatë për iteracion (K)", 1, 200, P["candidates"],
                                                 key=S.key("ts_k")))
        P["tenure"] = int(pc[1].number_input("Tabu tenure", 1, 1000, P["tenure"], key=S.key("ts_ten")))
    else:
        P["population"] = int(pc[0].number_input("Popullata", 4, 200, P["population"], key=S.key("ga_pop")))
        P["elite"] = int(pc[1].number_input("Elita", 0, 50, P["elite"], key=S.key("ga_el")))
        P["crossover_rate"] = pc[2].slider("p_c (kryqëzimi)", 0.0, 1.0, P["crossover_rate"], key=S.key("ga_pc"))
        P["mutation_rate"] = pc[3].slider("p_m (mutacioni)", 0.0, 1.0, P["mutation_rate"], key=S.key("ga_pm"))
        P["tournament"] = int(pc[0].number_input("Turneu", 2, 20, P["tournament"], key=S.key("ga_t")))
P.update({"operators": ops, "max_segment": max_seg, "tie_break": tie_break})

actions = control_bar(MODULE.key)
if actions.reset:
    S.reset()
    st.rerun()
if actions.example:      # "Gjenero shembull" = generate and evaluate the initial solution
    perm = initial_permutation(g, init_method, make_rng(seed))
    ev = eliminate(g, perm)
    hv, chosen = best_subset(ev.staircase(), (g.n, g.n))
    S.set("init", {"perm": perm, "degrees": ev.degrees, "capped": ev.capped, "points": ev.staircase(),
                   "chosen": chosen, "hv": hv, "method": init_method})
init = S.get("init")
if init:
    st.markdown(f"**Zgjidhja fillestare** ({CONSTRUCTIONS[init['method']]}): gjerësia në t = 0 = "
                f"**{'501 (> 500, e penalizuar)' if init['capped'] else max(init['degrees'])}**, "
                f"{len(init['points'])} pika në shkallë, HV i ≤ 20 pikave = **{init['hv']:,.0f}** "
                f"({init['hv'] / g.n ** 2:.4%} e n²).")
else:
    st.caption("Shtypni **🎲 Gjenero shembull** për të krijuar dhe vlerësuar zgjidhjen fillestare.")

if actions.run:
    prog = st.progress(0.0, text="Optimizimi po fillon…")
    live = st.empty()
    buf: list[dict] = []
    last = [0.0]

    def on_step(row: dict) -> None:
        buf.append(row)
        now = time.perf_counter()
        if now - last[0] > 0.4:
            last[0] = now
            prog.progress(min(row["evaluations"] / max_evals, 1.0),
                          text=f"Vlerësime {row['evaluations']}/{max_evals} · HV i arkivit / n² = {row['archive']:.6f}")
            live.line_chart(pd.DataFrame(buf).set_index("evaluations")[["best", "archive"]], height=200)

    res = optimize(g, algorithm, params=P, init_method=init_method, seed=seed, max_evals=max_evals,
                   time_limit_s=time_limit, callback=on_step)
    prog.empty()
    live.empty()
    S.set("result", res)
    S.set("result_problem", problem_id)

# ------------------------------------------------------------------ 3. results
st.subheader("3 · Rezultatet")
res = S.get("result")
if res is not None:
    sol = res.solution
    w0 = next((w for w, t in sol.points if t == 0), None)
    st.markdown(f"Algoritmi: **{ALGORITHMS[res.params['algorithm']]}** · fillimi: "
                f"**{CONSTRUCTIONS[res.params['init']]}** · seed {res.params['seed']}")
    k = st.columns(4)
    k[0].metric("Hypervolume (HV)", f"{sol.hv:,.0f}",
                delta=f"{sol.hv - res.details['f_init'] * g.n ** 2:+,.0f} nga fillimi")
    k[1].metric("Score zyrtar (−HV)", f"{sol.score:,.0f}")
    k[2].metric("HV / n²", f"{sol.hv_ratio:.5f}")
    k[3].metric("Gjerësia për torso të plotë (t = 0)", w0 if w0 is not None else "–")
    result_summary(res, STAT_LABELS)
else:
    st.info("Shtypni **▶ Ekzekuto** për të nisur optimizimin.")

tabs = st.tabs(["📈 Konvergjenca", "🎯 Fronti Pareto dhe dorëzimi", "🧩 Vizualizimi i torso-s",
                "⚖️ Krahasimi i algoritmeve", "📥 Vlerëso një dorëzim"])

with tabs[0]:
    if res is not None:
        st.altair_chart(convergence_chart(res.details["history"]), width="stretch")
        st.caption("Vija **arkivi** është HV i dorëzimit më të mirë (≤ 20 vektorë nga të gjitha permutacionet e "
                   "vlerësuara); **më e mira** është HV i permutacionit më të mirë të vetëm; **aktuale** është "
                   "zgjidhja aktuale (HC/SA/Tabu) ose mesatarja e popullatës (GA). Vlerat janë HV / n².")
        info = res.details["algorithm_info"]
        if "T0" in info:
            st.caption(f"SA: T₀ = {info['T0']:.3g} (nga kalibrimi), T përfundimtare = {info['T_final']:.3g}.")
        st.caption(f"Kriteri i ndalimit: {res.details['stop_reason']}.")

with tabs[1]:
    if res is not None:
        sol = res.solution
        st.altair_chart(pareto_chart(sol.points, res.details["archive"], res.details["init_points"], g.n),
                        width="stretch")
        rows = []
        for (w, t), x in zip(sol.points, sol.vectors):
            ok = not evaluate_submission(g, [x])[2]
            rows.append({"Gjerësia": w, "Pragu t": t, "Madhësia e torso-s": g.n - t,
                         "I vlefshëm": "✅" if ok else "❌"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Çdo rresht është një vektor vendimi [p₁…pₙ, t] i kontrolluar me rregullat zyrtare "
                   "(permutacion, 0 ≤ t ≤ n−1). HV llogaritet me pikë reference (n, n).")
        pid = S.get("result_problem") or st.selectbox("ID e problemit për dorëzim", list(PROBLEM_IDS.values()),
                                                      key=S.key("pid"))
        st.download_button("⬇️ Shkarko dorëzimin (JSON, formati zyrtar)", submission_json(sol, pid),
                           file_name=f"torso_{pid}.json", mime="application/json", key=S.key("dl"))

with tabs[2]:
    if res is not None:
        sol = res.solution
        labels = [f"t = {t} · madhësia {g.n - t} · gjerësia {w}" for w, t in sol.points]
        pick = st.selectbox("Vektori që vizualizohet", range(len(labels)), index=len(labels) - 1,
                            format_func=lambda i: labels[i], key=S.key("pick"))
        x = sol.vectors[pick]
        perm, t = x[:-1], x[-1]
        ev = eliminate(g, perm)
        st.altair_chart(degree_profile_chart(ev.degrees, t), width="stretch")
        st.caption(f"Shkalla e çdo nyjeje në momentin e eliminimit. Torso = pozicionet ≥ t (blu); gjerësia = "
                   f"maksimumi në torso = **{ev.width(t)}**. Prefiksi (gri) eliminohet dhe nuk numërohet "
                   f"(kufiri {MAX_TW} vlen kudo).")
        if g.n <= 60:
            st.markdown(arc_diagram_svg(g, perm, t), unsafe_allow_html=True)
        else:
            st.caption("Diagrami i plotë i grafit vizatohet vetëm për grafe të vegjël (n ≤ 60), p.sh. shembulli i "
                       "README-së; për instancat zyrtare përdoret profili i shkallëve më sipër.")
    elif inst_key == "readme":
        st.markdown("**Shembulli i README-së zyrtare:** x = [0, 1, 2, 4, 5, 3, 6, 8, 9, 7, 6] → torso me madhësi 4 "
                    "dhe gjerësi 2.")
        st.markdown(arc_diagram_svg(g, README_EXAMPLE_VECTOR[:-1], README_EXAMPLE_VECTOR[-1]),
                    unsafe_allow_html=True)

with tabs[3]:
    st.markdown("Të gjitha algoritmet ekzekutohen me **të njëjtin buxhet vlerësimesh**, të njëjtën zgjidhje "
                "fillestare dhe disa seed-e, për të matur cilësinë, kohën dhe stabilitetin.")
    cc = st.columns([2, 1.2, 1, 1.4])
    cmp_algos = cc[0].multiselect("Algoritmet", list(ALGORITHMS), default=list(ALGORITHMS),
                                  format_func=lambda a: ALGO_SHORT[a], key=S.key("cmp_algos"))
    seeds_txt = cc[1].text_input("Seed-et", "1, 2, 3", key=S.key("cmp_seeds"))
    cmp_evals = int(cc[2].number_input("Vlerësime", 10, 50_000, min(SUGGESTED_EVALS.get(inst_key, 300), 300),
                                       key=S.key(f"cmp_evals_{inst_key}")))
    cmp_init = cc[3].selectbox("Fillimi", list(CONSTRUCTIONS), format_func=CONSTRUCTIONS.get, key=S.key("cmp_init"))
    try:
        seeds = [int(s) for s in seeds_txt.replace(";", ",").split(",") if s.strip()]
    except ValueError:
        seeds = []
        st.error("Seed-et duhet të jenë numra të plotë të ndarë me presje.")
    est = len(cmp_algos) * len(seeds) * cmp_evals
    st.caption(f"Gjithsej {est:,} vlerësime.")
    if st.button("⚖️ Ekzekuto krahasimin", key=S.key("btn_cmp"), disabled=not (cmp_algos and seeds)):
        bar = st.progress(0.0, text="Krahasimi po ekzekutohet…")
        rows = run_comparison(g, cmp_algos, seeds, cmp_evals, None, cmp_init,
                              progress=lambda f: bar.progress(f, text=f"{f:.0%}"))
        bar.empty()
        S.set("cmp", {"rows": rows, "init": cmp_init, "evals": cmp_evals})
    cmp = S.get("cmp")
    if cmp:
        rows = cmp["rows"]
        summ = summarize(rows)
        st.markdown(f"**Përmbledhje** ({len(rows)} ekzekutime, fillimi {CONSTRUCTIONS[cmp['init']]}, "
                    f"{cmp['evals']} vlerësime secili)")
        st.dataframe(pd.DataFrame([{
            "Algoritmi": ALGORITHMS[s["algorithm"]], "HV mesatar": round(s["hv_mean"], 1),
            "Devijimi std": round(s["hv_std"], 1), "Më i miri": s["hv_best"], "Më i keqi": s["hv_worst"],
            "HV / n² (mes.)": round(s["ratio_mean"], 6), "Koha (s)": round(s["time_mean"], 2),
            "Iteracione": round(s["iterations_mean"]), "Vlerësime": round(s["evaluations_mean"]),
            "Të vlefshme": round(s["valid_mean"]), "> 500": round(s["capped_mean"]),
        } for s in summ]), hide_index=True, width="stretch")
        g1, g2 = st.columns(2)
        g1.markdown("**Konvergjenca (mesatarja ± std)**")
        g1.altair_chart(comparison_convergence_chart(convergence(rows)), width="stretch")
        g2.markdown("**Shpërndarja e HV-së sipas seed-it**")
        g2.altair_chart(hv_box_chart([{"Algoritmi": ALGO_SHORT[r.algorithm], "Seed": r.seed, "HV": r.hv}
                                      for r in rows]), width="stretch")
        with st.expander("Të gjitha ekzekutimet"):
            st.dataframe(pd.DataFrame([{"Algoritmi": ALGO_SHORT[r.algorithm], "Seed": r.seed, "HV": r.hv,
                                        "Score (−HV)": r.score, "Gjerësia t=0": r.width_t0,
                                        "Koha (s)": round(r.time_s, 2), "Iteracione": r.iterations,
                                        "Vlerësime": r.evaluations, "Të vlefshme": r.valid} for r in rows]),
                         hide_index=True, width="stretch")
        best = max(summ, key=lambda s: s["hv_mean"])
        fastest = min(summ, key=lambda s: s["time_mean"])
        stable = min(summ, key=lambda s: s["hv_std"])
        st.caption(f"Në këto ekzekutime: HV mesatar më i lartë – {ALGO_SHORT[best['algorithm']]}; më i shpejti – "
                   f"{ALGO_SHORT[fastest['algorithm']]}; devijimi më i vogël – {ALGO_SHORT[stable['algorithm']]}. "
                   f"Me pak seed-e këto janë tregues, jo përfundime të përgjithshme.")

with tabs[4]:
    st.markdown("Ngjitni ose ngarkoni një dorëzim në formatin zyrtar "
                "(`[{\"decisionVector\": [x1, …], \"problem\": …, \"challenge\": …}]`) për ta vlerësuar "
                "me rregullat zyrtare mbi instancën aktuale.")
    sub_file = st.file_uploader("Skedar JSON", type=["json", "txt"], key=S.key("sub_up"))
    sub_text = st.text_area("…ose ngjiteni këtu", height=120, key=S.key("sub_txt"))
    if st.button("📥 Vlerëso dorëzimin", key=S.key("btn_eval")):
        raw = sub_file.getvalue().decode("utf-8") if sub_file is not None else sub_text
        try:
            vectors = parse_submission(raw)
        except (ValueError, KeyError) as e:
            st.error(f"Dorëzimi nuk mund të lexohet: {e}")
        else:
            pts, hv, problems = evaluate_submission(g, vectors)
            for p in problems:
                st.error(p)
            if pts:
                st.success(f"{len(pts)} vektorë të vlefshëm · HV = {hv:,.0f} · score zyrtar = {-hv:,.0f} · "
                           f"HV / n² = {hv / g.n ** 2:.5f}")
                st.dataframe(pd.DataFrame([{"Gjerësia": w, "Pragu t": t, "Madhësia e torso-s": g.n - t}
                                           for w, t in pts]), hide_index=True, width="stretch")
