"""Run the Blocked N-Queens benchmark suite and print Markdown tables.

Usage:  python scripts/nqueens_benchmark.py
The numbers in docs/nqueens_report.md were produced with this script.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_solver.nqueens import Board, HEURISTICS  # noqa: E402
from ai_solver.nqueens.analysis import check_heuristic, exact_cost_to_go, run_benchmark  # noqa: E402
from ai_solver.nqueens.generator import get_preset  # noqa: E402

CODES = [h.code for h in HEURISTICS.values()]
STATUS = {"feasible": "✔", "infeasible": "∅", "limit": "⏱"}


def main() -> None:
    rows = run_benchmark()
    by_inst: dict[str, dict] = {}
    for r in rows:
        by_inst.setdefault(r.instance, {"n": r.n, "b": r.blocked})[r.heuristic] = r
    print("| Instanca | N | Bllokime | " + " | ".join(f"{c} zgjer. / ms" for c in CODES) + " |")
    print("|---|---|---|" + "---|" * len(CODES))
    for name, d in by_inst.items():
        cells = [f"{STATUS[d[c].status]} {d[c].expanded:,} / {d[c].time_ms:.1f}" for c in CODES]
        print(f"| {name} | {d['n']} | {d['b']} | " + " | ".join(cells) + " |")
    print()
    print("| Heuristika | Zgjidhur | Zgjerime gjithsej | Koha gjithsej (ms) | Më pak zgjerime (instanca) |")
    print("|---|---|---|---|---|")
    for c in CODES:
        rs = [d[c] for d in by_inst.values()]
        wins = sum(1 for d in by_inst.values() if d[c].expanded == min(d[x].expanded for x in CODES))
        print(f"| {c} | {sum(r.status != 'limit' for r in rs)}/{len(rs)} | {sum(r.expanded for r in rs):,} "
              f"| {sum(r.time_ms for r in rs):.1f} | {wins} |")
    print()
    print("| Instanca | Heuristika | Gjendje | Rrugë qorre | Qorre të njohura | Shkelje adm. | Mbivlerësim maks. | Shkelje cons. |")
    print("|---|---|---|---|---|---|---|---|")
    for label, board in (("8×8 bosh", Board(8)), ("Shembulli ASP 4×4", get_preset("asp_example").board),
                         ("6×6 pa zgjidhje", get_preset("unsat6_hidden").board),
                         ("10×10 20% (seed 7)", get_preset("random10").board)):
        table = exact_cost_to_go(board)
        for key, h in HEURISTICS.items():
            c = check_heuristic(board, key, table)
            print(f"| {label} | {h.code} | {c.states:,} | {c.dead_states:,} | {c.dead_detected:,} ({c.dead_detection_rate:.0%}) "
                  f"| {c.admissibility_violations:,} | {c.max_overestimate:g} | {c.consistency_violations:,} |")


if __name__ == "__main__":
    main()
