"""Uniform result type returned by every solver in the project.

Every algorithm (A*, SAT, CP, metaheuristics) returns a :class:`SolverResult`
so the UI can render status, statistics, execution time and the step trace
in the same way for all four problems.

The :class:`Status` enum deliberately separates *found a solution* from
*proved optimal* and *proved no solution exists*: a solver may only report
``OPTIMAL`` or ``INFEASIBLE`` when it has a mathematical argument for it
(exhaustive search, admissible heuristic, UNSAT proof). Metaheuristics, for
example, normally report ``FEASIBLE`` because they cannot prove optimality.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Generic, TypeVar

T = TypeVar("T")


class Status(str, Enum):
    """Outcome of a solver run."""

    OPTIMAL = "optimal"            # solution found AND optimality proved
    FEASIBLE = "feasible"          # valid solution found, optimality not proved
    INFEASIBLE = "infeasible"      # proved that no solution exists (e.g. UNSAT)
    LIMIT_REACHED = "limit"        # stopped by time/node/iteration budget, no proof
    ERROR = "error"                # invalid input or internal failure

    @property
    def has_solution(self) -> bool:
        return self in (Status.OPTIMAL, Status.FEASIBLE)

    @property
    def is_proof(self) -> bool:
        """True when the status carries a guarantee (optimality or infeasibility)."""
        return self in (Status.OPTIMAL, Status.INFEASIBLE)


@dataclass(frozen=True)
class TraceStep:
    """One recorded step of an algorithm, shown in the UI step viewer.

    Attributes:
        index: 0-based position in the trace.
        action: short machine-friendly label (e.g. ``"expand"``, ``"conflict"``).
        description: human readable explanation of the step.
        data: optional snapshot needed to visualise the step (kept small).
    """

    index: int
    action: str
    description: str = ""
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class SolverResult(Generic[T]):
    """Result of a single solver run.

    Attributes:
        status: outcome, see :class:`Status`.
        solution: the problem-specific solution object, or ``None``.
        objective: objective value when the problem is an optimisation problem.
        stats: real counters measured during the run (nodes, conflicts, ...).
        elapsed_s: wall-clock execution time in seconds.
        trace: recorded algorithm steps (possibly truncated).
        trace_truncated: ``True`` if more steps happened than were recorded.
        message: short explanation of the outcome.
        params: parameters the run was executed with (for reproducibility).
    """

    status: Status
    solution: T | None = None
    objective: float | None = None
    stats: dict[str, int | float] = field(default_factory=dict)
    elapsed_s: float = 0.0
    trace: list[TraceStep] = field(default_factory=list)
    trace_truncated: bool = False
    message: str = ""
    params: dict[str, Any] = field(default_factory=dict)
    details: dict[str, Any] = field(default_factory=dict)   # problem-specific extras

    @property
    def has_solution(self) -> bool:
        return self.status.has_solution and self.solution is not None
