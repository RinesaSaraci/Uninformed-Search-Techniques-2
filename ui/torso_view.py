"""Charts (Altair) and an SVG arc diagram for the torso page."""

from __future__ import annotations

from html import escape

import altair as alt
import pandas as pd

from ai_solver.torso.model import Graph, eliminate

SERIES = {"best": "Më e mira (një permutacion)", "current": "Aktuale / mesatarja e popullatës",
          "archive": "Arkivi (≤ 20 vektorë)"}
ALGO_SHORT = {"hill_climbing": "HC", "simulated_annealing": "SA", "tabu_search": "Tabu", "genetic_algorithm": "GA"}


def convergence_chart(history: list[dict], height: int = 300) -> alt.Chart:
    rows = [{"Vlerësime": h["evaluations"], "Seria": SERIES[k], "HV / n²": h[k]}
            for h in history for k in SERIES]
    df = pd.DataFrame(rows)
    return (alt.Chart(df).mark_line(interpolate="step-after", strokeWidth=2)
            .encode(x="Vlerësime:Q", y=alt.Y("HV / n²:Q", scale=alt.Scale(zero=False)),
                    color=alt.Color("Seria:N", legend=alt.Legend(orient="bottom", title=None)),
                    tooltip=["Vlerësime", "Seria", alt.Tooltip("HV / n²:Q", format=".6f")])
            .properties(height=height))


def pareto_chart(chosen: list[tuple[int, int]], archive: list[tuple[int, int]], init: list[tuple[int, int]],
                 n: int, height: int = 340) -> alt.Chart:
    def frame(pts, label):
        return pd.DataFrame([{"Gjerësia": w, "Pragu t": t, "Madhësia e torso-s": n - t, "Bashkësia": label}
                             for w, t in pts])
    df = pd.concat([frame(init, "Zgjidhja fillestare"), frame(archive, "Arkivi"),
                    frame(chosen, "Dorëzimi (≤ 20)")], ignore_index=True)
    color = alt.Color("Bashkësia:N", scale=alt.Scale(domain=["Zgjidhja fillestare", "Arkivi", "Dorëzimi (≤ 20)"],
                                                    range=["#9CA3AF", "#93C5FD", "#DC2626"]),
                      legend=alt.Legend(orient="bottom", title=None))
    base = alt.Chart(df).encode(x=alt.X("Gjerësia:Q", title="Gjerësia e torso-s (min)"),
                                y=alt.Y("Pragu t:Q", title="Pragu t = n − madhësia (min)"), color=color,
                                tooltip=["Gjerësia", "Pragu t", "Madhësia e torso-s", "Bashkësia"])
    sub = df[df["Bashkësia"] == "Dorëzimi (≤ 20)"].sort_values("Gjerësia")
    stair = (alt.Chart(sub).mark_line(interpolate="step-after", color="#DC2626", opacity=0.5)
             .encode(x="Gjerësia:Q", y="Pragu t:Q"))
    return (stair + base.mark_circle(size=70, opacity=0.85)).properties(height=height)


def degree_profile_chart(degrees: list[int], t: int, height: int = 260) -> alt.Chart:
    df = pd.DataFrame({"Pozicioni": range(len(degrees)), "Shkalla në eliminim": degrees,
                       "Pjesa": ["Torso" if i >= t else "Prefiksi (eliminohet)" for i in range(len(degrees))]})
    bars = (alt.Chart(df).mark_bar()
            .encode(x=alt.X("Pozicioni:Q", title="Pozicioni në permutacion"),
                    y=alt.Y("Shkalla në eliminim:Q"),
                    color=alt.Color("Pjesa:N", scale=alt.Scale(domain=["Prefiksi (eliminohet)", "Torso"],
                                                               range=["#CBD5E1", "#4F46E5"]),
                                    legend=alt.Legend(orient="bottom", title=None)),
                    tooltip=["Pozicioni", "Shkalla në eliminim", "Pjesa"]))
    rule = alt.Chart(pd.DataFrame({"t": [t]})).mark_rule(color="#DC2626", strokeDash=[4, 3]).encode(x="t:Q")
    return (bars + rule).properties(height=height)


def comparison_convergence_chart(conv: dict, height: int = 320) -> alt.Chart:
    rows = []
    for a, (grid, mean, std) in conv.items():
        for e, m, s in zip(grid, mean, std):
            rows.append({"Vlerësime": float(e), "Algoritmi": ALGO_SHORT.get(a, a), "Mesatarja": float(m),
                         "Poshtë": float(m - s), "Lart": float(m + s)})
    df = pd.DataFrame(rows)
    color = alt.Color("Algoritmi:N", legend=alt.Legend(orient="bottom", title=None))
    band = alt.Chart(df).mark_area(opacity=0.15).encode(x="Vlerësime:Q", y=alt.Y("Poshtë:Q", title="HV i arkivit / n²",
                                                                                  scale=alt.Scale(zero=False)),
                                                        y2="Lart:Q", color=color)
    line = alt.Chart(df).mark_line(strokeWidth=2).encode(x="Vlerësime:Q", y="Mesatarja:Q", color=color,
                                                         tooltip=["Algoritmi", "Vlerësime",
                                                                  alt.Tooltip("Mesatarja:Q", format=".6f")])
    return (band + line).properties(height=height)


def hv_box_chart(rows: list[dict], height: int = 260) -> alt.Chart:
    df = pd.DataFrame(rows)
    box = alt.Chart(df).mark_boxplot(extent="min-max", size=36).encode(
        x=alt.X("Algoritmi:N", title=None), y=alt.Y("HV:Q", scale=alt.Scale(zero=False)))
    pts = alt.Chart(df).mark_circle(size=55, color="#111827", opacity=0.7).encode(
        x="Algoritmi:N", y="HV:Q", tooltip=["Algoritmi", "Seed", alt.Tooltip("HV:Q", format=",.0f")])
    return (box + pts).properties(height=height)


def arc_diagram_svg(g: Graph, perm: list[int], t: int, width: int = 760) -> str:
    """Vertices on a line in permutation order; original edges (grey, above), fill edges (red, below);
    torso vertices highlighted; out-degree at elimination shown under each vertex."""
    ev = eliminate(g, perm, record_fill=True)
    n = len(perm)
    pos = {v: i for i, v in enumerate(perm)}
    gap = (width - 40) / max(n - 1, 1)
    y = 150
    xs = [20 + i * gap for i in range(n)]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 300" width="100%" '
           f'style="max-width:{width}px;font-family:sans-serif;background:white">']
    tx = 20 + (t - 0.5) * gap
    out.append(f'<rect x="{tx:.1f}" y="10" width="{width - tx - 5:.1f}" height="280" fill="#EEF2FF" rx="8"/>')
    out.append(f'<text x="{tx + 6:.1f}" y="26" font-size="12" fill="#4338CA" font-weight="700">'
               f'TORSO (madhësia {n - t})</text>')

    def arc(a, b, color, up, dash=""):
        x1, x2 = xs[min(pos[a], pos[b])], xs[max(pos[a], pos[b])]
        r = (x2 - x1) / 2
        sweep = 1 if up else 0
        return (f'<path d="M{x1:.1f},{y} A{r:.1f},{min(r, 115):.1f} 0 0,{sweep} {x2:.1f},{y}" fill="none" '
                f'stroke="{color}" stroke-width="1.8"{dash}/>')

    for a, b in g.edges:
        out.append(arc(a, b, "#6B7280", True))
    for a, b in ev.fill_edges or []:
        out.append(arc(a, b, "#DC2626", False, ' stroke-dasharray="4 3"'))
    for i, v in enumerate(perm):
        torso = i >= t
        out.append(f'<circle cx="{xs[i]:.1f}" cy="{y}" r="11" fill="{"#4F46E5" if torso else "#E5E7EB"}" '
                   f'stroke="#374151"/><text x="{xs[i]:.1f}" y="{y + 4}" font-size="11" text-anchor="middle" '
                   f'fill="{"white" if torso else "#111827"}" font-weight="700">{escape(str(v))}</text>')
        if i < len(ev.degrees):
            out.append(f'<text x="{xs[i]:.1f}" y="{y + 30}" font-size="10" text-anchor="middle" '
                       f'fill="#6B7280">d={ev.degrees[i]}</text>')
    out.append('<text x="20" y="292" font-size="11" fill="#6B7280">gri sipër = brinjë origjinale · '
               'e kuqe poshtë = brinjë e shtuar nga eliminimi · d = shkalla dalëse në eliminim</text>')
    out.append("</svg>")
    return "".join(out)
