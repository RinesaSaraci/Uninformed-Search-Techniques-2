"""Control experiment: is the GA's advantage due to its randomised min-degree initial population?

Baseline "multi-start": evaluate N min-degree orders with random tie-breaking (no local search) and
keep the best <=20-point archive, with the same evaluation budget as the metaheuristics.

Usage:  python scripts/torso_control.py      (prints a Markdown table)
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_solver.common import make_rng  # noqa: E402
from ai_solver.torso.construct import min_degree_order  # noqa: E402
from ai_solver.torso.instances import load_instance  # noqa: E402
from ai_solver.torso.metaheuristics import Context  # noqa: E402

CASES = [("easy", 1500, [1, 2, 3, 4, 5]), ("medium", 400, [1, 2, 3])]


def main() -> None:
    print("| Instanca | Vlerësime | Seed | HV i arkivit | HV / n² | Gjerësia në t=0 | Koha CPU (s) |")
    print("|---|---|---|---|---|---|---|")
    for key, evals, seeds in CASES:
        g = load_instance(key)
        for seed in seeds:
            rng = make_rng(seed)
            ctx = Context(g, rng, evals, None, tie_break=False)
            c0 = time.process_time()
            while not ctx.stop():
                ctx.evaluate(min_degree_order(g, rng))
            sol = ctx.solution()
            w0 = next((w for w, t in sol.points if t == 0), None)
            print(f"| {key} | {evals} | {seed} | {sol.hv:,.0f} | {sol.hv_ratio:.5f} | {w0} | "
                  f"{time.process_time() - c0:.1f} |", flush=True)


if __name__ == "__main__":
    main()
