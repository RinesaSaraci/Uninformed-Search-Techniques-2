"""Run the torso algorithm comparison (several seeds) and write Markdown + convergence plots.

Usage:  python scripts/torso_benchmark.py
Writes docs/torso_experiments.md and docs/img/torso_*.png (used by docs/torso_report.md).
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ai_solver.torso.experiments import convergence, run_comparison, summarize  # noqa: E402
from ai_solver.torso.instances import load_instance  # noqa: E402
from ai_solver.torso.metaheuristics import ALGORITHMS  # noqa: E402

SCENARIOS = [
    ("A", "easy", "random", 1500, [1, 2, 3, 4, 5]),
    ("B", "easy", "min_degree", 1500, [1, 2, 3, 4, 5]),
    ("C", "medium", "min_degree", 400, [1, 2, 3]),
    ("D", "hard", "min_degree", 60, [1, 2]),
]
SHORT = {"hill_climbing": "HC", "simulated_annealing": "SA", "tabu_search": "TS", "genetic_algorithm": "GA"}


def main() -> None:
    out = ["# Rezultatet e eksperimenteve – Torso Decompositions", "",
           "Gjeneruar nga `scripts/torso_benchmark.py`. HV = hypervolume zyrtar (pika e referencës (n, n)), "
           "score zyrtar = −HV. Çdo algoritëm ka të njëjtin buxhet vlerësimesh.", ""]
    (ROOT / "docs" / "img").mkdir(parents=True, exist_ok=True)
    for tag, inst, init, evals, seeds in SCENARIOS:
        g = load_instance(inst)
        t0 = time.perf_counter()
        rows = run_comparison(g, seeds=seeds, max_evals=evals, init_method=init)
        out += [f"## Skenari {tag}: `{inst}` (n = {g.n}), zgjidhja fillestare `{init}`, "
                f"{evals} vlerësime, seed-e {seeds}", "",
                "| Algoritmi | HV mesatar | Devijimi std | Më i miri | Më i keqi | HV / n² | Gjerësia në t=0 (mes.) "
                "| Koha reale (s) | Koha CPU (s) | Iteracione | Vlerësime | Të vlefshme | > 500 |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for s in summarize(rows):
            w0 = [r.width_t0 for r in rows if r.algorithm == s["algorithm"]]
            out.append(f"| {ALGORITHMS[s['algorithm']]} | {s['hv_mean']:,.1f} | {s['hv_std']:,.1f} | {s['hv_best']:,.0f} "
                       f"| {s['hv_worst']:,.0f} | {s['ratio_mean']:.5f} | {sum(w0) / len(w0):.1f} | {s['time_mean']:.1f} | {s['cpu_mean']:.1f} "
                       f"| {s['iterations_mean']:.0f} | {s['evaluations_mean']:.0f} | {s['valid_mean']:.0f} "
                       f"| {s['capped_mean']:.0f} |")
        out += ["", "Për çdo ekzekutim (HV):", "",
                "| Algoritmi | " + " | ".join(f"seed {s}" for s in seeds) + " |",
                "|---|" + "---|" * len(seeds)]
        for a in ALGORITHMS:
            vals = {r.seed: r.hv for r in rows if r.algorithm == a}
            out.append(f"| {SHORT[a]} | " + " | ".join(f"{vals[s]:,.0f}" for s in seeds) + " |")
        conv = convergence(rows)
        fig, ax = plt.subplots(figsize=(7, 4))
        for a, (grid, mean, std) in conv.items():
            ax.plot(grid, mean, label=SHORT[a])
            ax.fill_between(grid, mean - std, mean + std, alpha=0.15)
        ax.set_xlabel("Vlerësime")
        ax.set_ylabel("HV i arkivit / n²")
        ax.set_title(f"Skenari {tag}: {inst}, fillimi {init} (mesatarja ± std, {len(seeds)} seed-e)")
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        img = f"img/torso_{tag}_{inst}_{init}.png"
        fig.savefig(ROOT / "docs" / img, dpi=110)
        plt.close(fig)
        out += ["", f"![Konvergjenca skenari {tag}]({img})", "",
                f"_Koha totale e skenarit: {time.perf_counter() - t0:.0f} s._", ""]
        (ROOT / "docs" / "torso_experiments.md").write_text("\n".join(out), encoding="utf-8")
        print(f"scenario {tag} done in {time.perf_counter() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
