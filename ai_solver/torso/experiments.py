"""Repeated runs (several seeds) and summary statistics for the algorithm comparison."""

from __future__ import annotations

import statistics
import time
from dataclasses import dataclass, field

import numpy as np

from .metaheuristics import ALGORITHMS, optimize
from .model import Graph


@dataclass
class RunRow:
    algorithm: str
    seed: int
    hv: float
    hv_ratio: float
    score: float
    width_t0: int
    time_s: float
    cpu_s: float
    iterations: int
    evaluations: int
    valid: int
    capped: int
    history: list[dict] = field(repr=False, default_factory=list)


def run_comparison(g: Graph, algorithms: list[str] | None = None, seeds: list[int] = (1, 2, 3),
                   max_evals: int = 500, time_limit_s: float | None = None, init_method: str = "min_degree",
                   progress=None) -> list[RunRow]:
    rows = []
    algorithms = list(algorithms or ALGORITHMS)
    total = len(algorithms) * len(seeds)
    for a in algorithms:
        for s in seeds:
            c0 = time.process_time()
            r = optimize(g, a, seed=s, max_evals=max_evals, time_limit_s=time_limit_s, init_method=init_method)
            cpu = time.process_time() - c0
            sol = r.solution
            w0 = next((w for w, t in sol.points if t == 0), None)
            rows.append(RunRow(a, s, sol.hv, sol.hv_ratio, sol.score, w0 if w0 is not None else -1,
                               r.elapsed_s, cpu, r.stats["iterations"], r.stats["evaluations"],
                               r.stats["valid_evaluations"], r.stats["capped_evaluations"], r.details["history"]))
            if progress:
                progress(len(rows) / total)
    return rows


def summarize(rows: list[RunRow]) -> list[dict]:
    out = []
    for a in dict.fromkeys(r.algorithm for r in rows):
        rs = [r for r in rows if r.algorithm == a]
        hv = [r.hv for r in rs]
        out.append({
            "algorithm": a, "runs": len(rs),
            "hv_mean": statistics.fmean(hv), "hv_std": statistics.pstdev(hv) if len(hv) > 1 else 0.0,
            "hv_best": max(hv), "hv_worst": min(hv),
            "ratio_mean": statistics.fmean(r.hv_ratio for r in rs),
            "time_mean": statistics.fmean(r.time_s for r in rs),
            "cpu_mean": statistics.fmean(r.cpu_s for r in rs),
            "iterations_mean": statistics.fmean(r.iterations for r in rs),
            "evaluations_mean": statistics.fmean(r.evaluations for r in rs),
            "valid_mean": statistics.fmean(r.valid for r in rs),
            "capped_mean": statistics.fmean(r.capped for r in rs),
        })
    return out


def convergence(rows: list[RunRow], points: int = 60) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Mean and std of the archive HV ratio vs. evaluations, per algorithm."""
    out = {}
    for a in dict.fromkeys(r.algorithm for r in rows):
        rs = [r for r in rows if r.algorithm == a and r.history]
        if not rs:
            continue
        max_e = max(r.history[-1]["evaluations"] for r in rs)
        grid = np.linspace(1, max_e, points)
        curves = []
        for r in rs:
            e = np.array([h["evaluations"] for h in r.history], dtype=float)
            v = np.array([h["archive"] for h in r.history], dtype=float)
            curves.append(np.interp(grid, e, v))
        c = np.vstack(curves)
        out[a] = (grid, c.mean(axis=0), c.std(axis=0))
    return out
