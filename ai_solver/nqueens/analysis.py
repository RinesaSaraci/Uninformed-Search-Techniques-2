"""Experimental analysis of the heuristics.

* ``exact_cost_to_go`` computes the true h*(n) for every reachable state by
  exhaustive enumeration (feasible for small boards).
* ``check_heuristic`` compares a heuristic with h* (admissibility) and checks
  h(n) <= 1 + h(n') on every edge (consistency) - an empirical companion to
  the mathematical proofs, able to produce concrete counter-examples.
* ``compare_heuristics`` / ``run_benchmark`` run A* with every heuristic on
  the same instances and collect the real measured statistics.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ai_solver.common import SolverResult

from .astar import astar
from .generator import PRESETS, random_board
from .heuristics import HEURISTICS
from .model import EMPTY_STATE, Board, SearchState

INF = math.inf


def exact_cost_to_go(board: Board, max_states: int = 300_000) -> dict[SearchState, float]:
    """h*(n) for every reachable state: N - k if completable, else inf."""
    table: dict[SearchState, float] = {}

    def solve(state: SearchState) -> bool:
        if len(table) > max_states:
            raise RuntimeError(f"more than {max_states} states; board too large for exact analysis")
        if board.is_goal(state):
            ok = True
        else:
            ok = False
            for _, child in board.successors(state):
                ok = solve(child) or ok      # visit every child: we need h* everywhere
        table[state] = float(board.n - state.k) if ok else INF
        return ok

    solve(EMPTY_STATE)
    return table


@dataclass
class HeuristicCheck:
    heuristic: str
    states: int = 0
    completable_states: int = 0
    dead_states: int = 0
    dead_detected: int = 0                    # dead states where h = inf
    admissibility_violations: int = 0          # h(n) > h*(n)
    max_overestimate: float = 0.0
    consistency_violations: int = 0            # h(n) > 1 + h(n')
    edges: int = 0
    example_violation: tuple[tuple[int, ...], float, float] | None = None  # (cols, h, h*)
    false_dead_ends: int = 0                   # h = inf on a completable state (unsound!)

    @property
    def admissible_on_instance(self) -> bool:
        return self.admissibility_violations == 0

    @property
    def dead_detection_rate(self) -> float:
        return self.dead_detected / self.dead_states if self.dead_states else 1.0


def check_heuristic(board: Board, key: str, table: dict[SearchState, float] | None = None) -> HeuristicCheck:
    h = HEURISTICS[key].fn
    table = table if table is not None else exact_cost_to_go(board)
    res = HeuristicCheck(heuristic=key)
    hv = {s: h(board, s) for s in table}
    for s, hstar in table.items():
        res.states += 1
        if math.isinf(hstar):
            res.dead_states += 1
            res.dead_detected += math.isinf(hv[s])
        else:
            res.completable_states += 1
            if math.isinf(hv[s]):
                res.false_dead_ends += 1
            if hv[s] > hstar:
                res.admissibility_violations += 1
                over = hv[s] - hstar
                if over > res.max_overestimate:
                    res.max_overestimate = over
                    res.example_violation = (s.cols, hv[s], hstar)
        for _, child in board.successors(s):
            res.edges += 1
            if hv[s] > 1 + hv[child]:        # inf <= 1 + inf holds in IEEE arithmetic
                res.consistency_violations += 1
    return res


@dataclass
class ComparisonRow:
    instance: str
    n: int
    blocked: int
    heuristic: str
    status: str
    expanded: int
    generated: int
    pruned: int
    max_frontier: int
    time_ms: float
    result: SolverResult = field(repr=False, default=None)  # type: ignore[assignment]


def compare_heuristics(board: Board, instance: str = "custom", keys: list[str] | None = None,
                       max_expansions: int | None = 200_000, time_limit_s: float | None = 15.0,
                       trace_limit: int = 1500) -> list[ComparisonRow]:
    rows = []
    for key in keys or list(HEURISTICS):
        r = astar(board, key, max_expansions=max_expansions, time_limit_s=time_limit_s,
                  trace_limit=trace_limit)
        rows.append(ComparisonRow(instance, board.n, len(board.blocked), HEURISTICS[key].code,
                                  r.status.value, r.stats["expanded"], r.stats["generated"],
                                  r.stats["pruned"], r.stats["max_frontier"],
                                  r.elapsed_s * 1000, r))
    return rows


def benchmark_instances() -> list[tuple[str, Board]]:
    """Fixed, reproducible benchmark suite (presets + seeded random boards)."""
    suite = [(p.label, p.board) for p in PRESETS]
    for n in (6, 8, 10, 12):
        suite.append((f"{n}×{n} bosh", Board(n)))
    for n, d, seed in ((8, 0.15, 1), (10, 0.15, 2), (12, 0.2, 3), (14, 0.2, 4)):
        suite.append((f"{n}×{n} {int(d * 100)}% (seed {seed}, e zgjidhshme)",
                      random_board(n, d, seed, ensure_solvable=True)))
    for n, d, seed in ((8, 0.3, 11), (10, 0.3, 12), (10, 0.35, 13)):
        suite.append((f"{n}×{n} {int(d * 100)}% (seed {seed}, pa garanci)",
                      random_board(n, d, seed, ensure_solvable=False)))
    return suite


def run_benchmark(max_expansions: int | None = 200_000, time_limit_s: float | None = 15.0) -> list[ComparisonRow]:
    rows: list[ComparisonRow] = []
    for name, board in benchmark_instances():
        rows.extend(compare_heuristics(board, name, max_expansions=max_expansions,
                                       time_limit_s=time_limit_s, trace_limit=0))
    return rows
