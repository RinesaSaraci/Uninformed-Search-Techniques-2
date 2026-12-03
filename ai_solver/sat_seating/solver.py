"""Solve the seating CNF with a CDCL SAT solver (PySAT backends).

Every ClauseGroup g gets a fresh selector variable s_g; its clauses are added
as (clause or not s_g) and the solver is called under the assumptions
{s_g}. This does not change satisfiability (all selectors are assumed true),
but on UNSAT the solver returns a *core*: a subset of selectors whose groups
are already contradictory together. The core is optionally shrunk with
deletion-based minimisation, giving an explanation in terms of the original
constraints ("these 3 pairs cannot hold together").

The solution is never produced by anything but the SAT model: decode() reads
the x(i,t) values and verify_seating() re-checks every constraint.
"""

from __future__ import annotations

import threading
import time

from pysat.solvers import Solver

from ai_solver.common import SolverResult, Status, Timer, TraceRecorder

from .cardinality import OWN
from .encoder import KIND_LABELS, Encoding, decode, encode
from .model import Seating, SeatingInstance, verify_seating

SOLVERS = {
    "glucose42": "Glucose 4.2",
    "minisat22": "MiniSat 2.2",
    "maplechrono": "MapleLCMDistChronoBT",
    "cadical195": "CaDiCaL 1.9.5 (pa kufi kohor)",
}
# PySAT cannot interrupt CaDiCaL, so the time limit is ignored for it.
NO_INTERRUPT = {"cadical195", "cadical153"}


class _Limited:
    """solve_limited() with a wall-clock limit enforced via solver.interrupt()."""

    def __init__(self, solver: Solver, interruptible: bool) -> None:
        self.s = solver
        self.interruptible = interruptible

    def __call__(self, assumptions: list[int], seconds: float | None) -> bool | None:
        if not self.interruptible:
            return self.s.solve(assumptions=assumptions)
        timer = None
        if seconds is not None:
            timer = threading.Timer(max(seconds, 0.0), self.s.interrupt)
            timer.start()
        try:
            res = self.s.solve_limited(assumptions=assumptions, expect_interrupt=True)
        finally:
            if timer is not None:
                timer.cancel()
            self.s.clear_interrupt()
        return res


def solve_seating(
    inst: SeatingInstance,
    *,
    encoding: str = OWN,
    gender_mode: str = "bounds",
    solver_name: str = "glucose42",
    time_limit_s: float | None = 60.0,
    explain_unsat: bool = True,
    minimize_core_s: float = 5.0,
) -> SolverResult[Seating]:
    trace = TraceRecorder(50)
    params = {"guests": inst.n_guests, "tables": inst.tables, "capacity": inst.capacity,
              "max_diff": inst.max_diff, "encoding": encoding, "gender_mode": gender_mode,
              "solver": solver_name, "time_limit_s": time_limit_s}
    trace.record("model", f"Modeli: {inst.n_guests} mysafirë ({len(inst.men)} M, {len(inst.women)} F), "
                 f"{inst.tables} tavolina × {inst.capacity} karrige, {len(inst.incompatible)} çifte të "
                 f"papajtueshme, {len(inst.together)} çifte bashkë.")

    with Timer() as total:
        with Timer() as t_enc:
            enc = encode(inst, encoding, gender_mode)
        bd = enc.breakdown()
        trace.record("encode", f"CNF: {enc.n_vars} variabla ({enc.n_primary} x(i,t) + {enc.n_aux} ndihmëse), "
                     f"{enc.n_clauses} klauzola. " + "; ".join(
                         f"{KIND_LABELS[k]}: {v['clauses']}" for k, v in bd.items()))

        selectors = {}
        top = enc.n_vars
        with Solver(name=solver_name, use_timer=True) as s:
            for g in enc.groups:
                top += 1
                selectors[top] = g
                for c in g.clauses:
                    s.add_clause(c + [-top])
            assumptions = list(selectors)
            limited = _Limited(s, solver_name not in NO_INTERRUPT)

            with Timer() as t_solve:
                sat = limited(assumptions, time_limit_s)
            solver_stats = s.accum_stats()
            stats: dict[str, int | float] = {
                "variables": enc.n_vars, "primary_vars": enc.n_primary, "aux_vars": enc.n_aux,
                "clauses": enc.n_clauses, "conflicts": solver_stats.get("conflicts", 0),
                "decisions": solver_stats.get("decisions", 0),
                "propagations": solver_stats.get("propagations", 0),
                "restarts": solver_stats.get("restarts", 0),
            }
            details = {"breakdown": bd, "encode_s": t_enc.elapsed, "solve_s": t_solve.elapsed,
                       "encoding_obj": enc}

            if sat is None:
                trace.record("limit", f"Solver-i u ndërpre pas {time_limit_s:g} s.")
                return SolverResult(Status.LIMIT_REACHED, stats=stats, elapsed_s=total.elapsed,
                                    trace=trace.steps, params=params, details=details, message=(
                                        f"Solver-i nuk përfundoi brenda {time_limit_s:g} s: formula as nuk "
                                        "u vërtetua SAT, as UNSAT. Shihni analizën paraprake për shkaqe "
                                        "të mundshme."))

            if sat:
                seating = decode(enc, s.get_model())
                checks = verify_seating(inst, seating)
                details["checks"] = checks
                trace.record("solve", f"SAT – solver-i gjeti një model në {t_solve.elapsed * 1000:.1f} ms "
                             f"({stats['conflicts']} konflikte, {stats['decisions']} vendime).")
                trace.record("decode", "Dekodimi: për çdo mysafir lexohet tavolina t ku x(i,t) = 1.")
                ok = all(c.ok for c in checks)
                trace.record("verify", "Verifikimi i pavarur: " + ("të gjitha kufizimet plotësohen."
                             if ok else "U GJET SHKELJE – gabim në enkodim."))
                if not ok:
                    raise AssertionError("SAT model violates the instance - encoding bug")
                return SolverResult(Status.FEASIBLE, solution=seating, stats=stats, elapsed_s=total.elapsed,
                                    trace=trace.steps, params=params, details=details,
                                    message="Formula është SAT: u gjet një vendosje që plotëson të gjitha "
                                            "kufizimet (problem kënaqshmërie, pa funksion objektiv).")

            # ---------------------------------------------------------- UNSAT
            trace.record("solve", f"UNSAT – solver-i vërtetoi që nuk ekziston asnjë model "
                         f"({stats['conflicts']} konflikte).")
            core_sel = list(s.get_core() or [])
            minimized = False
            if explain_unsat and core_sel:
                core_sel, minimized = _minimize_core(limited, core_sel, minimize_core_s)
            core = [selectors[v] for v in core_sel if v in selectors]
            details["core"] = [{"kind": g.kind, "key": g.key, "label": g.label} for g in core]
            details["core_minimized"] = minimized
            trace.record("core", f"Unsat core me {len(core)} kufizime"
                         + (" (i minimizuar)" if minimized else "") + ".")
            return SolverResult(Status.INFEASIBLE, stats=stats, elapsed_s=total.elapsed, trace=trace.steps,
                                params=params, details=details, message=(
                                    "Formula është UNSAT: solver-i vërtetoi që nuk ekziston asnjë vendosje "
                                    "që plotëson njëkohësisht të gjitha kufizimet. Nuk shfaqet asnjë vendosje."))


def _minimize_core(limited: _Limited, core: list[int], budget_s: float) -> tuple[list[int], bool]:
    """Deletion-based core minimisation within a time budget.

    Returns (core, fully_minimal). A selector is dropped when the remaining
    ones are still UNSAT; the solver's new (possibly smaller) core is adopted.
    """
    deadline = time.perf_counter() + budget_s
    confirmed: list[int] = []      # proven necessary (removing one makes the rest SAT)
    candidates = list(core)
    while candidates:
        v = candidates.pop(0)
        left = deadline - time.perf_counter()
        if left <= 0:
            return confirmed + [v] + candidates, False
        trial = confirmed + candidates
        res = limited(trial, left)
        if res is False:           # still UNSAT without v: drop it, adopt the solver's smaller core
            new_core = set(limited.s.get_core() or trial)
            candidates = [c for c in candidates if c in new_core]
        elif res is None:
            return confirmed + [v] + candidates, False
        else:                      # SAT without v: v is necessary
            confirmed.append(v)
    return confirmed, True


def encoding_only(inst: SeatingInstance, encoding: str = OWN, gender_mode: str = "bounds") -> Encoding:
    """Build the CNF without solving (for size comparisons in the UI)."""
    return encode(inst, encoding, gender_mode)
