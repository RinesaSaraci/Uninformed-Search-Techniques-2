"""Compare the CSP configurations on the Killer Sudoku examples (Markdown output).

Usage:  python scripts/killer_benchmark.py
The numbers in docs/killer_sudoku_report.md were produced with this script.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_solver.killer_sudoku import COMPARISON_CONFIGS, solve  # noqa: E402
from ai_solver.killer_sudoku.examples import get_example  # noqa: E402

ST = {"feasible": "✔", "infeasible": "∅", "limit": "⏱", "error": "!"}
NODES, SECONDS = 300_000, 20.0


def main() -> None:
    for key in ("easy", "givens", "medium", "hard", "unsat_hidden"):
        ex = get_example(key)
        print(f"**{ex.label}** ({len(ex.puzzle.cages)} kafaze, {len(ex.puzzle.givens)} numra fillestarë)\n")
        print("| Konfigurimi | Statusi | Nyje | Vendime | Backtracking | Eliminime | Koha (ms) |")
        print("|---|---|---|---|---|---|---|")
        for label, cfg in COMPARISON_CONFIGS.items():
            r = solve(ex.puzzle, cfg, max_nodes=NODES, time_limit_s=SECONDS, trace_limit=0)
            st = r.stats
            print(f"| {label} | {ST[r.status.value]} | {st['nodes']:,} | {st['assignments']:,} | {st['backtracks']:,} "
                  f"| {st['eliminations'] + st['root_eliminations']:,} | {r.elapsed_s * 1000:,.1f} |")
        print()


if __name__ == "__main__":
    main()
