"""Metaheuristics for SpOC-3 Torso Decompositions.

Search space: permutations of the n vertices (the threshold t is not searched:
one elimination gives the width W(t) for every t, see ``model.py``).

Objective of a permutation pi (maximised):
    f(pi) = HV*(pi) / n^2,  HV*(pi) = max hypervolume of <= 20 points taken from the
    staircase {(W(t), t)} of pi, reference point (n, n)  - exactly the official
    score of the best submission that uses pi only (normalised to [0, 1]).

Lexicographic tie-break (parameter ``tie_break``, default on): on the large plateaus of
HV*, a secondary term S(pi) = sum_i d_i^2 (total squared elimination degree, a fill-in
measure) is subtracted, scaled so that it is always < 1/n^2, i.e. smaller than the
smallest possible HV step (HV takes integer values). It therefore never changes the
order of two permutations with different HV*; it only guides the search across ties.
The reported results always use the official hypervolume only.

Archive: every evaluated permutation contributes its staircase points to a
non-dominated archive (each point remembers its permutation). The returned
submission is the best <= 20-point subset of the archive, so it may combine
several permutations - as the official format allows.

Neighbourhood operators (on the permutation):
    swap      exchange the vertices at two random positions
    insert    remove a vertex and re-insert it at another position
    reverse   reverse a random segment (length <= max_segment)
    guided    pick a position with probability ~ (d_i + 1)^2 (high elimination
              degree = width bottleneck) and re-insert its vertex elsewhere

Algorithms (all with the same evaluation/time budget as stopping criterion):
    hill_climbing        stochastic first-improvement, optional plateau moves,
                         random restarts by perturbing the best solution
    simulated_annealing  Metropolis acceptance exp(delta / T), geometric cooling,
                         T0 calibrated from sampled worsening moves
    tabu_search          best of K sampled neighbours, moved vertices are tabu for
                         ``tenure`` iterations, aspiration if a new best is found
    genetic_algorithm    tournament selection, order crossover (OX), mutation by
                         neighbourhood moves, elitism
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Callable

from ai_solver.common import SolverResult, Status, Timer, make_rng

from .construct import initial_permutation
from .model import MAX_VECTORS, Evaluation, Graph, TorsoSolution, best_subset, eliminate, nondominated

ALGORITHMS = {
    "hill_climbing": "Hill Climbing (stokastik, me rinisje)",
    "simulated_annealing": "Simulated Annealing",
    "tabu_search": "Tabu Search",
    "genetic_algorithm": "Genetic Algorithm",
}

DEFAULT_PARAMS: dict[str, dict] = {
    "common": {"operators": {"swap": 1.0, "insert": 1.0, "reverse": 0.5, "guided": 2.0}, "max_segment": 30,
               "tie_break": True},
    "hill_climbing": {"accept_equal": True, "patience": 150, "restart_strength": 8},
    "simulated_annealing": {"p0": 0.4, "final_ratio": 1e-3, "calibration_samples": 20},
    "tabu_search": {"candidates": 10, "tenure": 15},
    "genetic_algorithm": {"population": 16, "elite": 2, "tournament": 3, "crossover_rate": 0.8,
                          "mutation_rate": 0.6, "init_mutations": 6},
}


# ------------------------------------------------------------------ evaluation context
@dataclass
class Context:
    g: Graph
    rng: random.Random
    max_evals: int | None
    time_limit_s: float | None
    k: int = MAX_VECTORS
    tie_break: bool = True
    evals: int = 0
    capped: int = 0
    archive: dict[tuple[int, int], tuple[int, ...]] = field(default_factory=dict)
    history: list[dict] = field(default_factory=list)
    _archive_hv: float = 0.0
    _dirty: bool = False
    _timer: Timer = field(default_factory=Timer)
    callback: Callable[[dict], None] | None = None

    def __post_init__(self) -> None:
        self.ref = (self.g.n, self.g.n)
        self.norm = float(self.g.n * self.g.n)
        self._timer.__enter__()

    @property
    def elapsed(self) -> float:
        return self._timer.elapsed

    def stop(self) -> bool:
        return (self.max_evals is not None and self.evals >= self.max_evals) or \
               (self.time_limit_s is not None and self.elapsed >= self.time_limit_s)

    def evaluate(self, perm: list[int]) -> tuple[float, Evaluation]:
        self.evals += 1
        ev = eliminate(self.g, perm)
        if ev.capped:
            self.capped += 1
        pts = ev.staircase()
        hv, _ = best_subset(pts, self.ref, self.k)
        self._merge(pts, perm)
        f = hv / self.norm
        if self.tie_break:
            n3 = self.g.n ** 3
            s = n3 if ev.capped else sum(d * d for d in ev.degrees)
            f -= s / ((n3 + 1) * self.norm)
        return f, ev

    def _merge(self, pts: list[tuple[int, int]], perm: list[int]) -> None:
        new = [p for p in pts if p not in self.archive]
        if not new:
            return
        front = set(nondominated(list(self.archive) + new))
        if not any(p in front for p in new):
            return
        key = tuple(perm)
        for p in new:
            if p in front:
                self.archive[p] = key
        for p in [p for p in self.archive if p not in front]:
            del self.archive[p]
        self._dirty = True

    def archive_hv(self) -> float:
        if self._dirty:
            self._archive_hv, _ = best_subset(list(self.archive), self.ref, self.k)
            self._dirty = False
        return self._archive_hv / self.norm

    def record(self, iteration: int, current: float, best: float, **extra) -> None:
        row = {"iteration": iteration, "evaluations": self.evals, "time_s": self.elapsed,
               "current": current, "best": best, "archive": self.archive_hv(), **extra}
        self.history.append(row)
        if self.callback:
            self.callback(row)

    def solution(self) -> TorsoSolution:
        hv, chosen = best_subset(list(self.archive), self.ref, self.k)
        chosen = sorted(chosen)
        vectors = [list(self.archive[p]) + [p[1]] for p in chosen]
        return TorsoSolution(vectors, chosen, hv, self.g.n)


# ------------------------------------------------------------------ neighbourhood
def random_move(perm: list[int], ev: Evaluation, rng: random.Random, operators: dict[str, float],
                max_segment: int) -> tuple[list[int], tuple[int, ...], str]:
    """Return (neighbour, moved vertices, operator name). The input is not modified."""
    n = len(perm)
    names = [k for k, w in operators.items() if w > 0]
    op = rng.choices(names, weights=[operators[k] for k in names])[0]
    p = list(perm)
    if op == "swap":
        i, j = rng.sample(range(n), 2)
        p[i], p[j] = p[j], p[i]
        return p, (p[i], p[j]), op
    if op == "reverse":
        L = rng.randint(2, max(2, min(max_segment, n)))
        i = rng.randrange(0, n - L + 1)
        p[i:i + L] = reversed(p[i:i + L])
        return p, (p[i], p[i + L - 1]), op
    if op == "guided":
        weights = [(d + 1) ** 2 for d in ev.degrees]       # degrees known up to a cap position
        i = rng.choices(range(len(weights)), weights=weights)[0]
    else:  # insert
        i = rng.randrange(n)
    v = p.pop(i)
    j = rng.randrange(n - 1)
    j = j + 1 if j >= i else j                             # a position different from i
    p.insert(j, v)
    return p, (v,), op


def perturb(perm: list[int], ev: Evaluation, rng: random.Random, strength: int, ops, seg) -> list[int]:
    p = perm
    for _ in range(strength):
        p, _, _ = random_move(p, ev, rng, ops, seg)
    return p


def order_crossover(a: list[int], b: list[int], rng: random.Random) -> list[int]:
    """OX: keep a[i:j] in place, fill the rest with b's order."""
    n = len(a)
    i, j = sorted(rng.sample(range(n + 1), 2))
    keep = set(a[i:j])
    rest = [v for v in b if v not in keep]
    return rest[:i] + a[i:j] + rest[i:]


# ------------------------------------------------------------------ algorithms
def _hill_climbing(ctx: Context, start: list[int], P: dict) -> dict:
    ops, seg = P["operators"], P["max_segment"]
    cur = start
    f_cur, ev_cur = ctx.evaluate(cur)
    best, f_best, ev_best = cur, f_cur, ev_cur
    stall = restarts = it = accepted = 0
    ctx.record(0, f_cur, f_best)
    while not ctx.stop():
        it += 1
        cand, _, _ = random_move(cur, ev_cur, ctx.rng, ops, seg)
        f, ev = ctx.evaluate(cand)
        if f > f_cur or (P["accept_equal"] and f == f_cur):
            stall = 0 if f > f_cur else stall + 1
            cur, f_cur, ev_cur = cand, f, ev
            accepted += 1
        else:
            stall += 1
        if f_cur > f_best:
            best, f_best, ev_best = cur, f_cur, ev_cur
        if P["patience"] and stall >= P["patience"] and not ctx.stop():
            restarts += 1
            cur = perturb(best, ev_best, ctx.rng, P["restart_strength"], ops, seg)
            f_cur, ev_cur = ctx.evaluate(cur)
            stall = 0
        ctx.record(it, f_cur, f_best)
    return {"best": best, "f_best": f_best, "ev_best": ev_best, "iterations": it,
            "accepted": accepted, "restarts": restarts}


def _simulated_annealing(ctx: Context, start: list[int], P: dict) -> dict:
    ops, seg = P["operators"], P["max_segment"]
    cur = start
    f_cur, ev_cur = ctx.evaluate(cur)
    best, f_best, ev_best = cur, f_cur, ev_cur
    # calibrate T0 so that an average worsening move is accepted with probability p0
    worse = []
    for _ in range(P["calibration_samples"]):
        if ctx.stop():
            break
        cand, _, _ = random_move(cur, ev_cur, ctx.rng, ops, seg)
        f, ev = ctx.evaluate(cand)
        if f < f_cur:
            worse.append(f_cur - f)
        if f > f_best:
            best, f_best, ev_best = cand, f, ev
    T0 = (sum(worse) / len(worse)) / -math.log(P["p0"]) if worse else 1e-6
    steps = max(1, (ctx.max_evals or 10_000) - ctx.evals)
    alpha = P["final_ratio"] ** (1.0 / steps)
    T = T0
    it = accepted = accepted_worse = 0
    ctx.record(0, f_cur, f_best, temperature=T)
    while not ctx.stop():
        it += 1
        cand, _, _ = random_move(cur, ev_cur, ctx.rng, ops, seg)
        f, ev = ctx.evaluate(cand)
        delta = f - f_cur
        if delta >= 0 or ctx.rng.random() < math.exp(delta / T):
            if delta < 0:
                accepted_worse += 1
            cur, f_cur, ev_cur = cand, f, ev
            accepted += 1
        if f_cur > f_best:
            best, f_best, ev_best = cur, f_cur, ev_cur
        T = max(T * alpha, 1e-12)
        ctx.record(it, f_cur, f_best, temperature=T)
    return {"best": best, "f_best": f_best, "ev_best": ev_best, "iterations": it, "accepted": accepted,
            "accepted_worse": accepted_worse, "T0": T0, "T_final": T}


def _tabu_search(ctx: Context, start: list[int], P: dict) -> dict:
    ops, seg = P["operators"], P["max_segment"]
    cur = start
    f_cur, ev_cur = ctx.evaluate(cur)
    best, f_best, ev_best = cur, f_cur, ev_cur
    tabu: dict[int, int] = {}                     # vertex -> iteration until which it is tabu
    it = aspirations = worsening = 0
    ctx.record(0, f_cur, f_best)
    while not ctx.stop():
        it += 1
        cands = []
        for _ in range(P["candidates"]):
            if ctx.stop():
                break
            cand, moved, _ = random_move(cur, ev_cur, ctx.rng, ops, seg)
            f, ev = ctx.evaluate(cand)
            cands.append((f, cand, ev, moved))
        if not cands:
            break
        cands.sort(key=lambda c: c[0], reverse=True)
        chosen = None
        for f, cand, ev, moved in cands:
            is_tabu = any(tabu.get(v, 0) >= it for v in moved)
            if not is_tabu:
                chosen = (f, cand, ev, moved)
                break
            if f > f_best:                        # aspiration criterion
                aspirations += 1
                chosen = (f, cand, ev, moved)
                break
        if chosen is None:                        # everything tabu: take the best anyway
            chosen = cands[0]
        f, cand, ev, moved = chosen
        if f < f_cur:
            worsening += 1
        cur, f_cur, ev_cur = cand, f, ev
        for v in moved:
            tabu[v] = it + P["tenure"]
        if f_cur > f_best:
            best, f_best, ev_best = cur, f_cur, ev_cur
        ctx.record(it, f_cur, f_best)
    return {"best": best, "f_best": f_best, "ev_best": ev_best, "iterations": it,
            "aspirations": aspirations, "worsening_moves": worsening}


def _genetic_algorithm(ctx: Context, start: list[int], P: dict, init_method: str) -> dict:
    ops, seg = P["operators"], P["max_segment"]
    size = max(4, P["population"])
    pop: list[tuple[float, list[int], Evaluation]] = []
    f0, ev0 = ctx.evaluate(start)
    pop.append((f0, start, ev0))
    while len(pop) < size and not ctx.stop():
        base = initial_permutation(ctx.g, "min_degree_random" if init_method != "random" else "random", ctx.rng)
        f_b, ev_b = ctx.evaluate(base)
        child = perturb(base, ev_b, ctx.rng, P["init_mutations"], ops, seg)
        f, ev = ctx.evaluate(child)
        pop.append(max((f_b, base, ev_b), (f, child, ev), key=lambda x: x[0]))
    pop.sort(key=lambda x: x[0], reverse=True)
    gen = crossovers = mutations = 0
    ctx.record(0, sum(p[0] for p in pop) / len(pop), pop[0][0])

    def tournament():
        return max(ctx.rng.sample(pop, min(P["tournament"], len(pop))), key=lambda x: x[0])

    while not ctx.stop():
        gen += 1
        nxt = pop[:P["elite"]]
        while len(nxt) < size and not ctx.stop():
            a, b = tournament(), tournament()
            if ctx.rng.random() < P["crossover_rate"]:
                child = order_crossover(a[1], b[1], ctx.rng)
                crossovers += 1
            else:
                child = list(a[1])
            if ctx.rng.random() < P["mutation_rate"]:
                child = perturb(child, a[2], ctx.rng, ctx.rng.randint(1, 3), ops, seg)
                mutations += 1
            f, ev = ctx.evaluate(child)
            nxt.append((f, child, ev))
        pop = sorted(nxt, key=lambda x: x[0], reverse=True)
        ctx.record(gen, sum(p[0] for p in pop) / len(pop), pop[0][0])
    f_best, best, ev_best = pop[0]
    return {"best": best, "f_best": f_best, "ev_best": ev_best, "iterations": gen,
            "crossovers": crossovers, "mutations": mutations, "population": size}


def optimize(
    g: Graph,
    algorithm: str = "simulated_annealing",
    *,
    params: dict | None = None,
    init_method: str = "min_degree",
    seed: int | None = 0,
    max_evals: int | None = 500,
    time_limit_s: float | None = 60.0,
    callback: Callable[[dict], None] | None = None,
) -> SolverResult[TorsoSolution]:
    """Run one metaheuristic and return the best submission found (<= 20 vectors)."""
    if algorithm not in ALGORITHMS:
        raise ValueError(f"unknown algorithm '{algorithm}'")
    P = {**DEFAULT_PARAMS["common"], **DEFAULT_PARAMS[algorithm], **(params or {})}
    rng = make_rng(seed)
    ctx = Context(g, rng, max_evals, time_limit_s, tie_break=P["tie_break"], callback=callback)
    start = initial_permutation(g, init_method, rng)
    init_ctx = Context(g, make_rng(0), None, None, tie_break=False)          # not counted in the budget
    f_init, ev_init = init_ctx.evaluate(start)
    run = {"hill_climbing": _hill_climbing, "simulated_annealing": _simulated_annealing,
           "tabu_search": _tabu_search}.get(algorithm)
    info = run(ctx, start, P) if run else _genetic_algorithm(ctx, start, P, init_method)
    sol = ctx.solution()
    elapsed = ctx.elapsed
    stats = {"evaluations": ctx.evals, "iterations": info["iterations"],
             "valid_evaluations": ctx.evals - ctx.capped, "capped_evaluations": ctx.capped,
             "archive_points": len(ctx.archive), "submission_vectors": len(sol.vectors)}
    for key in ("accepted", "accepted_worse", "restarts", "aspirations", "worsening_moves",
                "crossovers", "mutations"):
        if key in info:
            stats[key] = info[key]
    stop_reason = ("buxheti i vlerësimeve" if max_evals is not None and ctx.evals >= max_evals
                   else "kufiri kohor" if time_limit_s is not None and elapsed >= time_limit_s else "kriteri i algoritmit")
    best_hv_single, _ = best_subset(info["ev_best"].staircase(), ctx.ref, ctx.k)
    details = {"history": ctx.history, "best_perm": info["best"], "best_degrees": info["ev_best"].degrees,
               "best_capped": info["ev_best"].capped, "f_best_single": best_hv_single / ctx.norm, "f_init": f_init,
               "init_points": ev_init.staircase(), "archive": sorted(ctx.archive), "stop_reason": stop_reason,
               "algorithm_info": {k: v for k, v in info.items() if k not in ("best", "ev_best")}}
    return SolverResult(
        Status.FEASIBLE, solution=sol, objective=sol.hv, stats=stats, elapsed_s=elapsed,
        params={"algorithm": algorithm, "init": init_method, "seed": seed, "max_evals": max_evals,
                "time_limit_s": time_limit_s, **P},
        details=details,
        message=(f"U gjet një bashkësi me {len(sol.vectors)} vektorë të vlefshëm, HV = {sol.hv:,.0f} "
                 f"({sol.hv_ratio:.4%} e n²). Ndalimi: {stop_reason}. Metaheuristikat nuk e vërtetojnë "
                 "optimalitetin."))
