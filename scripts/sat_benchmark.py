"""Run the party-seating experiments and print Markdown tables.

Usage:  python scripts/sat_benchmark.py
The numbers in docs/sat_report.md were produced with this script.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_solver.sat_seating.cardinality import ENCODING_LABELS  # noqa: E402
from ai_solver.sat_seating.diagnostics import diagnose  # noqa: E402
from ai_solver.sat_seating.generator import PRESETS, get_preset  # noqa: E402
from ai_solver.sat_seating.solver import solve_seating  # noqa: E402

ST = {"feasible": "SAT", "infeasible": "UNSAT", "limit": "⏱ pa përfundim"}
LIMIT = 20.0


def main() -> None:
    print("| Shembulli | Pritet | Solver-i | Variabla | Klauzola | Zgjidhja (ms) | Konflikte | Core | Analiza paraprake |")
    print("|---|---|---|---|---|---|---|---|---|")
    for p in PRESETS:
        inst = p.build()
        r = solve_seating(inst, time_limit_s=LIMIT)
        core = len(r.details.get("core", [])) or "–"
        bad = [d.title for d in diagnose(inst) if not d.ok]
        print(f"| {p.label} | {'SAT' if p.expected_sat else 'UNSAT'} | {ST[r.status.value]} | {r.stats['variables']:,} "
              f"| {r.stats['clauses']:,} | {r.details['solve_s'] * 1000:,.1f} | {r.stats['conflicts']:,} | {core} "
              f"| {'❌ ' + bad[0] if bad else '✅'} |")
    print()
    for key in ("mixed", "gender_tight"):
        inst = get_preset(key).build()
        print(f"**{get_preset(key).label}**\n")
        print("| Enkodimi | Gjinia | Statusi | Variabla | Klauzola | Enkodimi (ms) | Zgjidhja (ms) | Konflikte |")
        print("|---|---|---|---|---|---|---|---|")
        for gm in ("bounds", "pb"):
            for e, label in ENCODING_LABELS.items():
                r = solve_seating(inst, encoding=e, gender_mode=gm, time_limit_s=LIMIT, explain_unsat=False)
                print(f"| {label} | {gm} | {ST[r.status.value]} | {r.stats['variables']:,} | {r.stats['clauses']:,} "
                      f"| {r.details['encode_s'] * 1000:,.1f} | {r.details['solve_s'] * 1000:,.1f} | {r.stats['conflicts']:,} |")
        print()


if __name__ == "__main__":
    main()
