"""A* search for Blocked N-Queens.

    f(n) = g(n) + h(n)
    g(n) = k, queens placed so far (path cost, 1 per action)
    h(n) = estimate of the remaining cost (see ``heuristics.py``)
    f(n) = estimated cost of the cheapest solution through n

Implementation details
* Frontier: binary heap (``heapq``) ordered by (f, -g, insertion order).
  Ties on f are broken in favour of deeper nodes, then FIFO. The same rule
  is used for every heuristic so comparisons are fair.
* Goal test when a node is *expanded* (popped), as in textbook A*.
* Closed set of expanded placements. Because rows are filled in a fixed
  order the search graph is a tree, so duplicates cannot occur; the closed
  set is kept as a safeguard and ``duplicates`` is reported (expected 0).
* Children with h = inf are not inserted (``pruned``). This is sound only
  because every heuristic returns inf exclusively on proven dead ends.
* If the frontier becomes empty the instance is proved unsolvable: the
  tree is finite and only provably dead branches were discarded.
"""

from __future__ import annotations

import heapq
import itertools
import math

from ai_solver.common import Budget, SolverResult, Status, Timer, TraceRecorder

from .heuristics import HEURISTICS, HeuristicFn
from .model import EMPTY_STATE, Board, SearchState, find_violations


def astar(
    board: Board,
    heuristic: str | HeuristicFn = "matching",
    *,
    max_expansions: int | None = 500_000,
    time_limit_s: float | None = 30.0,
    trace_limit: int = 1500,
) -> SolverResult[list[tuple[int, int]]]:
    """Run A* and return a :class:`SolverResult` with real search statistics.

    Args:
        board: the instance.
        heuristic: key of ``HEURISTICS`` or a callable ``h(board, state)``.
        max_expansions / time_limit_s: search budget (``None`` = unlimited).
        trace_limit: maximum number of recorded steps for the step viewer.
    """
    if isinstance(heuristic, str):
        h_name, h = heuristic, HEURISTICS[heuristic].fn
    else:
        h_name, h = getattr(heuristic, "__name__", "custom"), heuristic

    params = {"n": board.n, "blocked": len(board.blocked), "heuristic": h_name,
              "max_expansions": max_expansions, "time_limit_s": time_limit_s}
    trace = TraceRecorder(trace_limit)
    budget = Budget(time_limit_s=time_limit_s, max_steps=max_expansions)
    stats = {"expanded": 0, "generated": 0, "pruned": 0, "max_frontier": 0,
             "duplicates": 0, "h_evaluations": 0}

    def evaluate(state: SearchState) -> float:
        stats["h_evaluations"] += 1
        return h(board, state)

    def finish(status: Status, solution=None, message: str = "") -> SolverResult:
        return SolverResult(status=status, solution=solution,
                            objective=float(board.n) if solution else None,
                            stats=stats, elapsed_s=timer.elapsed, trace=trace.steps,
                            trace_truncated=trace.truncated, message=message, params=params)

    with Timer() as timer:
        budget.start()
        counter = itertools.count()
        h0 = evaluate(EMPTY_STATE)
        trace.record("start", f"Gjendja fillestare: tabelë bosh, h = {_fmt(h0)}.",
                     cols=(), g=0, h=h0, f=h0, children=[], frontier=0)
        if math.isinf(h0):
            return finish(Status.INFEASIBLE, message=(
                "Heuristika vërtetoi që në gjendjen fillestare se nuk ekziston zgjidhje "
                "(h = ∞): asnjë nyje nuk u zgjerua."))

        frontier: list[tuple[float, int, int, SearchState]] = [(h0, 0, next(counter), EMPTY_STATE)]
        closed: set[tuple[int, ...]] = set()

        while frontier:
            if budget.exhausted():
                return finish(Status.LIMIT_REACHED, message=(
                    f"Kërkimi u ndal ({budget.reason}). Nuk u gjet zgjidhje dhe nuk u "
                    "vërtetua mosekzistenca e saj."))

            f, neg_g, _, state = heapq.heappop(frontier)
            if state.cols in closed:
                stats["duplicates"] += 1
                continue
            closed.add(state.cols)

            g = -neg_g
            if board.is_goal(state):
                queens = state.queens()
                assert not find_violations(board, queens), "A* produced an invalid state"
                trace.record("goal", f"Testi i qëllimit: të {board.n} mbretëreshat janë vendosur. "
                             f"Zgjidhja u gjet me f = g = {g}.",
                             cols=state.cols, g=g, h=0.0, f=f, children=[], frontier=len(frontier))
                return finish(Status.FEASIBLE, queens, message=(
                    f"U gjet zgjidhje pas {stats['expanded']} zgjerimeve. Çdo zgjidhje ka "
                    f"kosto N = {board.n}, prandaj kostoja e saj është minimale."))

            stats["expanded"] += 1
            budget.tick()
            children: list[tuple[int, float | None]] = []
            for c, child in board.successors(state):
                stats["generated"] += 1
                hc = evaluate(child)
                if math.isinf(hc):
                    stats["pruned"] += 1
                    children.append((c, None))
                    continue
                heapq.heappush(frontier, (g + 1 + hc, -(g + 1), next(counter), child))
                children.append((c, hc))
            stats["max_frontier"] = max(stats["max_frontier"], len(frontier))
            trace.record(
                "expand",
                f"Zgjerohet nyja me {g} mbretëresha (f = {_fmt(f)}, g = {g}, h = {_fmt(f - g)}). "
                f"Rreshti {state.k + 1}: {len(children)} pasardhës, "
                f"{sum(1 for _, x in children if x is None)} të krasitur (h = ∞).",
                cols=state.cols, g=g, h=f - g, f=f, children=children, frontier=len(frontier))

        return finish(Status.INFEASIBLE, message=(
            "Frontier-i u zbraz pa arritur qëllimin: u vërtetua që konfigurimi nuk ka zgjidhje "
            "(pema e kërkimit është e fundme dhe u hodhën vetëm degë me h = ∞, që janë "
            "të vërtetuara si qorre)."))


def _fmt(x: float) -> str:
    return "∞" if math.isinf(x) else f"{x:g}"
