"""Backtracking CSP solver for Killer Sudoku with switchable techniques.

Variable ordering  ``static``      first unassigned cell (row-major)
                   ``mrv``         Minimum Remaining Values: fewest legal values
                   ``degree``      Degree heuristic: most constraints with
                                   unassigned variables
                   ``mrv_degree``  MRV, ties broken by the degree heuristic
Value ordering     ``ascending``   1, 2, ..., 9
                   ``lcv``         Least Constraining Value: values that remove
                                   the fewest options from unassigned neighbours
Inference          ``none``        plain backtracking: a value is accepted if it
                                   violates no constraint whose variables are
                                   assigned (duplicates, cage sum exceeded or
                                   wrong when the cage is full)
                   ``fc``          Forward Checking: after X = v remove v from
                                   every unassigned neighbour; restrict the other
                                   cells of X's cage to values compatible with the
                                   remaining sum (bounds on k distinct digits);
                                   fail on an empty domain
                   ``propagation`` Constraint propagation to a fixpoint (MAC):
                                   arc consistency of the != constraints
                                   (singleton elimination), generalized arc
                                   consistency of every cage (support search over
                                   the cage tuples), hidden singles in units

"Legal values" for MRV/LCV are the current domains when inference is on.
With ``none`` the domains never shrink, so legal values are computed on
demand by consistency checks against the current assignment.

All inference rules are sound (they only remove values that appear in no
solution extending the current assignment), so an exhausted search proves
that the puzzle has no solution.
"""

from __future__ import annotations

from dataclasses import dataclass

from ai_solver.common import Budget, SolverResult, Status, Timer, TraceRecorder

from .model import ALL, PEERS, UNITS, UNITS_OF, KillerPuzzle, bits, max_sum, min_sum, name, validate, verify_solution

VAR_ORDERS = {"static": "Statik (rresht pas rreshti)", "mrv": "MRV", "degree": "Degree",
              "mrv_degree": "MRV + Degree (barazimet)"}
VALUE_ORDERS = {"ascending": "Rritëse (1→9)", "lcv": "LCV"}
INFERENCES = {"none": "Asnjë (vetëm kontroll konsistence)", "fc": "Forward Checking",
              "propagation": "Propagim i plotë (AC + GAC kafazesh + hidden singles)"}


@dataclass(frozen=True)
class CSPConfig:
    var_order: str = "mrv_degree"
    value_order: str = "lcv"
    inference: str = "propagation"

    def __post_init__(self) -> None:
        if self.var_order not in VAR_ORDERS or self.value_order not in VALUE_ORDERS \
                or self.inference not in INFERENCES:
            raise ValueError(f"invalid configuration {self}")

    @property
    def label(self) -> str:
        parts = []
        parts.append({"static": "BT", "mrv": "MRV", "degree": "Degree", "mrv_degree": "MRV+Degree"}[self.var_order])
        if self.value_order == "lcv":
            parts.append("LCV")
        parts.append({"none": "", "fc": "FC", "propagation": "Propagim"}[self.inference])
        return " + ".join(p for p in parts if p)


COMPARISON_CONFIGS: dict[str, CSPConfig] = {
    "Backtracking bazik": CSPConfig("static", "ascending", "none"),
    "BT + MRV": CSPConfig("mrv", "ascending", "none"),
    "BT + MRV + Degree": CSPConfig("mrv_degree", "ascending", "none"),
    "BT + Forward Checking": CSPConfig("static", "ascending", "fc"),
    "MRV + LCV + FC": CSPConfig("mrv", "lcv", "fc"),
    "MRV + Degree + LCV + FC": CSPConfig("mrv_degree", "lcv", "fc"),
    "MRV + Degree + LCV + Propagim": CSPConfig("mrv_degree", "lcv", "propagation"),
}


class _Limit(Exception):
    pass


class _Solver:
    def __init__(self, p: KillerPuzzle, cfg: CSPConfig, trace: TraceRecorder, budget: Budget,
                 max_solutions: int) -> None:
        self.p, self.cfg, self.trace, self.budget = p, cfg, trace, budget
        self.max_solutions = max_solutions
        self.cages = p.cages
        self.cage_of = p.cage_of()
        self.neighbors = [set(PEERS[i]) for i in range(81)]
        for c in self.cages:
            for i in c.cells:
                self.neighbors[i].update(j for j in c.cells if j != i)
        self.dom = [ALL] * 81
        self.val = [0] * 81
        self.trail: list[tuple[int, int, int]] = []          # (cell, old domain, old value)
        self.solutions: list[list[int]] = []
        self.removed: list[tuple[int, int, str]] | None = None  # (cell, value, reason) for the trace
        self.stats = {"nodes": 0, "assignments": 0, "backtracks": 0, "eliminations": 0,
                      "root_eliminations": 0, "consistency_checks": 0, "rejected_values": 0,
                      "wipeouts": 0, "cage_gac_calls": 0}

    # ------------------------------------------------------------ primitives
    def _set(self, i: int, dom: int, val: int | None = None) -> None:
        self.trail.append((i, self.dom[i], self.val[i]))
        self.dom[i] = dom
        if val is not None:
            self.val[i] = val

    def undo(self, mark: int) -> None:
        while len(self.trail) > mark:
            i, d, v = self.trail.pop()
            self.dom[i], self.val[i] = d, v

    def restrict(self, i: int, allowed: int, reason: str) -> bool:
        """dom[i] &= allowed. Returns False on a wipe-out."""
        old = self.dom[i]
        new = old & allowed
        if new == old:
            return True
        self._set(i, new)
        gone = old & ~new
        self.stats["eliminations"] += gone.bit_count()
        if self.removed is not None:
            self.removed.extend((i, v, reason) for v in bits(gone))
        if new == 0:
            self.stats["wipeouts"] += 1
            return False
        return True

    def tracing(self) -> bool:
        return self.trace.enabled and len(self.trace.steps) < self.trace.max_steps

    def snapshot(self) -> dict:
        return {"grid": tuple(self.val), "dom": tuple(self.dom)}

    # ----------------------------------------------------- consistency (none)
    def consistent(self, i: int, v: int) -> bool:
        self.stats["consistency_checks"] += 1
        if any(self.val[j] == v for j in self.neighbors[i]):
            return False
        k = self.cage_of[i]
        if k is not None:
            cage = self.cages[k]
            s = v + sum(self.val[j] for j in cage.cells if j != i)
            unassigned = sum(1 for j in cage.cells if j != i and self.val[j] == 0)
            if s > cage.total or (unassigned == 0 and s != cage.total):
                return False
        return True

    def legal(self, i: int) -> int:
        if self.cfg.inference != "none":
            return self.dom[i]
        return sum(1 << v for v in bits(self.dom[i]) if self.consistent(i, v))

    # -------------------------------------------------------------- ordering
    def degree(self, i: int) -> int:
        return sum(1 for j in self.neighbors[i] if self.val[j] == 0)

    def select(self) -> int | None:
        free = [i for i in range(81) if self.val[i] == 0]
        if not free:
            return None
        order = self.cfg.var_order
        if order == "static":
            return free[0]
        if order == "degree":
            return max(free, key=lambda i: (self.degree(i), -i))
        sizes = {i: self.legal(i).bit_count() for i in free}
        best = min(sizes.values())
        tied = [i for i in free if sizes[i] == best]
        if order == "mrv" or len(tied) == 1:
            return tied[0]
        return max(tied, key=lambda i: (self.degree(i), -i))

    def order_values(self, i: int, legal: int) -> list[tuple[int, int | None]]:
        vals = bits(legal)
        if self.cfg.value_order == "ascending":
            return [(v, None) for v in vals]
        free_nb = [j for j in self.neighbors[i] if self.val[j] == 0]
        nb_legal = {j: self.legal(j) for j in free_nb}
        scored = [(sum(1 for j in free_nb if nb_legal[j] >> v & 1), v) for v in vals]
        return [(v, cost) for cost, v in sorted(scored)]

    # ------------------------------------------------------------- inference
    def forward_check(self, i: int, v: int) -> bool:
        for j in self.neighbors[i]:
            if self.val[j] == 0 and not self.restrict(j, ~(1 << v), f"FC: {name(i)} = {v}"):
                return False
        k = self.cage_of[i]
        return k is None or self.cage_bounds(k)

    def cage_bounds(self, k: int) -> bool:
        """Remaining-sum bounds for the unassigned cells of cage k (uses assigned values only)."""
        cage = self.cages[k]
        free = [j for j in cage.cells if self.val[j] == 0]
        rest = cage.total - sum(self.val[j] for j in cage.cells)
        m = len(free)
        if m == 0:
            return rest == 0
        if not min_sum(m) <= rest <= max_sum(m):
            self.stats["wipeouts"] += 1
            return False
        lo, hi = rest - max_sum(m - 1), rest - min_sum(m - 1)
        allowed = sum(1 << w for w in range(max(lo, 1), min(hi, 9) + 1))
        why = f"FC: shuma e mbetur e kafazit = {rest}"
        return all(self.restrict(j, allowed, why) for j in free)

    def propagate(self, dirty: set[int]) -> bool:
        """Fixpoint of singleton elimination, cage GAC and hidden singles."""
        dirty_cages = {self.cage_of[i] for i in dirty if self.cage_of[i] is not None}
        dirty_units = {id(u): u for i in dirty for u in UNITS_OF[i]}
        done_singletons: set[tuple[int, int]] = set()
        while dirty or dirty_cages or dirty_units:
            while dirty:
                i = dirty.pop()
                d = self.dom[i]
                if d == 0:
                    return False
                if d.bit_count() == 1 and (i, d) not in done_singletons:
                    done_singletons.add((i, d))
                    v = d.bit_length() - 1
                    for j in self.neighbors[i]:
                        if self.dom[j] >> v & 1:
                            if not self.restrict(j, ~d, f"AC: {name(i)} = {v}"):
                                return False
                            self._mark(j, dirty, dirty_cages, dirty_units)
            if dirty_cages:
                k = dirty_cages.pop()
                changed = self.cage_gac(k)
                if changed is None:
                    return False
                for j in changed:
                    self._mark(j, dirty, dirty_cages, dirty_units)
                continue
            if dirty_units:
                _, unit = dirty_units.popitem()
                changed = self.hidden_singles(unit)
                if changed is None:
                    return False
                for j in changed:
                    self._mark(j, dirty, dirty_cages, dirty_units)
        return True

    def _mark(self, j, dirty, dirty_cages, dirty_units) -> None:
        dirty.add(j)
        if self.cage_of[j] is not None:
            dirty_cages.add(self.cage_of[j])
        for u in UNITS_OF[j]:
            dirty_units[id(u)] = u

    def cage_gac(self, k: int) -> list[int] | None:
        """Keep only values that appear in some valid tuple of cage k."""
        self.stats["cage_gac_calls"] += 1
        cage = self.cages[k]
        cells = sorted(cage.cells, key=lambda j: self.dom[j].bit_count())
        n = len(cells)
        support = [0] * n
        cur = [0] * n
        target = cage.total
        complete = [self.dom[j] for j in cells]

        def bounds_ok(remaining: int, used: int, need: int) -> bool:
            free = [v for v in range(1, 10) if not used >> v & 1]
            return sum(free[:remaining]) <= need <= sum(free[-remaining:]) if remaining else need == 0

        def dfs(idx: int, used: int, s: int) -> bool:          # True = every value supported, stop
            if idx == n:
                if s == target:
                    for t in range(n):
                        support[t] |= 1 << cur[t]
                    return support == complete
                return False
            if not bounds_ok(n - idx, used, target - s):
                return False
            for v in bits(self.dom[cells[idx]] & ~used):
                if s + v > target:
                    break
                cur[idx] = v
                if dfs(idx + 1, used | 1 << v, s + v):
                    return True
            return False

        dfs(0, 0, 0)
        changed = []
        for t, j in enumerate(cells):
            if support[t] != self.dom[j]:
                if not self.restrict(j, support[t], f"GAC kafazi {k + 1} (shuma {target})"):
                    return None
                changed.append(j)
        return changed

    def hidden_singles(self, unit: list[int]) -> list[int] | None:
        changed = []
        for v in range(1, 10):
            where = [j for j in unit if self.dom[j] >> v & 1]
            if not where:
                self.stats["wipeouts"] += 1
                return None
            if len(where) == 1 and self.dom[where[0]] != 1 << v:
                if not self.restrict(where[0], 1 << v, f"Hidden single: {v} vetëm këtu në njësi"):
                    return None
                changed.append(where[0])
        return changed

    def infer(self, i: int, v: int) -> bool:
        if self.cfg.inference == "fc":
            return self.forward_check(i, v)
        if self.cfg.inference == "propagation":
            return self.propagate({i})
        return True

    # ---------------------------------------------------------------- search
    def initialise(self) -> bool:
        """Install givens and run the root inference (counted separately)."""
        for i, v in self.p.givens.items():
            self.dom[i], self.val[i] = 1 << v, v
        for i, v in self.p.givens.items():
            if any(self.val[j] == v for j in self.neighbors[i]):
                return False
        ok = True
        if self.cfg.inference == "fc":
            ok = all(self.forward_check(i, v) for i, v in self.p.givens.items()) and \
                all(self.cage_bounds(k) for k in range(len(self.cages)))
        elif self.cfg.inference == "propagation":
            ok = self.propagate(set(range(81)))
        else:
            for cage in self.cages:
                vals = [self.val[j] for j in cage.cells if self.val[j]]
                if sum(vals) > cage.total or (len(vals) == len(cage.cells) and sum(vals) != cage.total):
                    ok = False
        self.stats["root_eliminations"] = self.stats["eliminations"]
        self.stats["eliminations"] = 0
        self.trail.clear()
        return ok

    def search(self) -> bool:
        if self.budget.exhausted():
            raise _Limit
        self.budget.tick()
        self.stats["nodes"] += 1
        i = self.select()
        if i is None:
            grid = list(self.val)
            self.solutions.append(grid)
            if self.tracing():
                self.trace.record("solution", f"Të gjitha qelizat kanë vlerë: zgjidhja #{len(self.solutions)}.",
                                  **self.snapshot())
            return len(self.solutions) >= self.max_solutions
        legal = self.legal(i)
        if self.tracing():
            why = {"static": "renditje statike", "mrv": f"MRV: {legal.bit_count()} vlera të ligjshme",
                   "degree": f"Degree: {self.degree(i)} fqinjë të pacaktuar",
                   "mrv_degree": f"MRV: {legal.bit_count()} vlera, degree {self.degree(i)}"}[self.cfg.var_order]
            self.trace.record("select", f"Zgjidhet {name(i)} ({why}). Domeni: {bits(legal)}.",
                              cell=i, domain=bits(legal), **self.snapshot())
        for v, cost in self.order_values(i, legal):
            if self.cfg.inference == "none" and not self.consistent(i, v):
                self.stats["rejected_values"] += 1
                continue
            mark = len(self.trail)
            self._set(i, 1 << v, v)
            self.stats["assignments"] += 1
            self.removed = [] if self.tracing() else None
            ok = self.infer(i, v)
            if self.removed is not None:
                lcv = f" (LCV: heq {cost} opsione te fqinjët)" if cost is not None else ""
                removed = self.removed
                msg = (f"Provohet {name(i)} = {v}{lcv}. " +
                       (f"Inferenca eliminon {len(removed)} vlera." if self.cfg.inference != "none" else ""))
                if not ok:
                    msg += " Domen bosh → dështim."
                self.trace.record("assign" if ok else "wipeout", msg, cell=i, value=v,
                                  removed=[(j, w) for j, w, _ in removed],
                                  reasons=sorted({r for _, _, r in removed})[:6], **self.snapshot())
            self.removed = None
            found_before = len(self.solutions)
            if ok and self.search():
                return True
            self.undo(mark)
            if len(self.solutions) > found_before:
                continue                       # subtree produced a solution: undo, but not a failure
            self.stats["backtracks"] += 1
            if self.tracing():
                self.trace.record("backtrack", f"Backtracking: hiqet {name(i)} = {v}, rikthehen domenet.",
                                  cell=i, value=v, **self.snapshot())
        return False


def solve(
    puzzle: KillerPuzzle,
    config: CSPConfig = CSPConfig(),
    *,
    max_solutions: int = 1,
    max_nodes: int | None = 2_000_000,
    time_limit_s: float | None = 30.0,
    trace_limit: int = 3000,
) -> SolverResult[list[int]]:
    """Solve (or count up to ``max_solutions`` solutions of) a Killer Sudoku."""
    params = {"config": config.label, "var_order": config.var_order, "value_order": config.value_order,
              "inference": config.inference, "max_solutions": max_solutions, "max_nodes": max_nodes,
              "time_limit_s": time_limit_s}
    trace = TraceRecorder(trace_limit, enabled=trace_limit > 0)
    counts = puzzle.count_constraints()
    errors = [x.message for x in validate(puzzle) if x.level == "error"]
    with Timer() as timer:
        if errors:
            return SolverResult(Status.ERROR, elapsed_s=timer.elapsed, params=params,
                                message="Konfigurimi është i pavlefshëm: " + " ".join(errors))
        budget = Budget(time_limit_s=time_limit_s, max_steps=max_nodes).start()
        s = _Solver(puzzle, config, trace, budget, max_solutions)
        limited = False
        root_ok = s.initialise()
        if trace.enabled:
            trace.record("start", f"Fillimi: {len(puzzle.givens)} numra fillestarë, {len(puzzle.cages)} kafaze. "
                         + (f"Propagimi fillestar eliminoi {s.stats['root_eliminations']} vlera."
                            if config.inference != "none" else "") + ("" if root_ok else " Kontradiktë që në fillim."),
                         **s.snapshot())
        if root_ok:
            try:
                s.search()
            except _Limit:
                limited = True
    stats = {"variables": 81, "givens": len(puzzle.givens), "constraints": counts["global_total"],
             "binary_constraints": counts["binary_neq"] + counts["cage_sum"], **s.stats}
    details = {"constraint_counts": counts, "n_solutions": len(s.solutions), "solutions": s.solutions}
    common = dict(stats=stats, elapsed_s=timer.elapsed, trace=trace.steps, trace_truncated=trace.truncated,
                  params=params, details=details)
    if s.solutions:
        grid = s.solutions[0]
        details["checks"] = verify_solution(puzzle, grid)
        assert all(ok for _, ok, _ in details["checks"]), "solver returned an invalid grid"
        unique = None if limited or max_solutions < 2 else len(s.solutions) == 1
        details["unique"] = unique
        msg = "U gjet një zgjidhje që respekton të gjitha rregullat."
        if max_solutions >= 2:
            msg += {True: " Kërkimi i plotë vërtetoi që zgjidhja është unike.",
                    False: " Puzzle-i ka më shumë se një zgjidhje.",
                    None: " Uniciteti nuk u vërtetua (kufiri u arrit)."}[unique]
        return SolverResult(Status.FEASIBLE, solution=grid, message=msg, **common)
    if limited:
        return SolverResult(Status.LIMIT_REACHED, message=f"Kërkimi u ndal ({budget.reason}) pa zgjidhje dhe pa "
                            "vërtetim që nuk ka zgjidhje.", **common)
    return SolverResult(Status.INFEASIBLE, message="Nuk ekziston zgjidhje: " + (
        "kontradiktë në numrat fillestarë/kafaze që para kërkimit." if not root_ok else
        "kërkimi i plotë (me inferencë korrekte) i shteroi të gjitha mundësitë."), **common)
