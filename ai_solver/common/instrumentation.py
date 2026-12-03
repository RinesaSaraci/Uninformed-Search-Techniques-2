"""Measurement helpers shared by all solvers: timing, step tracing and budgets."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Any

from .result import TraceStep


class Timer:
    """Context manager measuring wall-clock time with ``time.perf_counter``.

    Example:
        >>> with Timer() as t:
        ...     do_work()
        >>> t.elapsed
    """

    def __init__(self) -> None:
        self._start: float | None = None
        self._end: float | None = None

    def __enter__(self) -> "Timer":
        self._start = time.perf_counter()
        self._end = None
        return self

    def __exit__(self, *exc: object) -> None:
        self._end = time.perf_counter()

    @property
    def elapsed(self) -> float:
        """Seconds elapsed (live value while still running)."""
        if self._start is None:
            return 0.0
        end = self._end if self._end is not None else time.perf_counter()
        return end - self._start


class TraceRecorder:
    """Collects :class:`TraceStep` objects up to ``max_steps``.

    Recording stops silently after the limit so that large searches do not
    exhaust memory; ``truncated`` tells the UI that the trace is partial.
    ``total`` still counts every step that was offered.
    """

    def __init__(self, max_steps: int = 500, enabled: bool = True) -> None:
        if max_steps < 0:
            raise ValueError("max_steps must be non-negative")
        self.max_steps = max_steps
        self.enabled = enabled
        self.steps: list[TraceStep] = []
        self.total = 0

    def record(self, action: str, description: str = "", **data: Any) -> None:
        self.total += 1
        if self.enabled and len(self.steps) < self.max_steps:
            self.steps.append(TraceStep(len(self.steps), action, description, data))

    @property
    def truncated(self) -> bool:
        return self.enabled and self.total > len(self.steps)


@dataclass
class Budget:
    """Resource limits for a search. ``None`` means unlimited.

    Call :meth:`start` once, then :meth:`tick` for every unit of work
    (node expansion, iteration, ...). :meth:`exhausted` reports whether any
    limit was hit; ``reason`` explains which one.
    """

    time_limit_s: float | None = None
    max_steps: int | None = None
    steps: int = field(default=0, init=False)
    reason: str | None = field(default=None, init=False)
    _t0: float = field(default=0.0, init=False, repr=False)

    def start(self) -> "Budget":
        self.steps = 0
        self.reason = None
        self._t0 = time.perf_counter()
        return self

    def tick(self, n: int = 1) -> None:
        self.steps += n

    def exhausted(self) -> bool:
        if self.max_steps is not None and self.steps >= self.max_steps:
            self.reason = f"step limit {self.max_steps} reached"
        elif self.time_limit_s is not None and time.perf_counter() - self._t0 >= self.time_limit_s:
            self.reason = f"time limit {self.time_limit_s:g}s reached"
        return self.reason is not None


def make_rng(seed: int | None) -> random.Random:
    """Return an isolated RNG so runs with the same seed are reproducible."""
    return random.Random(seed)
