"""Blocked N-Queens solved with A* search.

    model.py       board, blocked cells, search state, successor function, checker
    heuristics.py  heuristics H1-H4 with admissibility/consistency notes
    astar.py       A* search returning ai_solver.common.SolverResult
    generator.py   reproducible instance generation and preset examples
    analysis.py    exact h*, empirical admissibility/consistency checks, benchmarks
"""

from .astar import astar
from .heuristics import HEURISTICS
from .model import Board, SearchState, find_violations, is_valid_solution

__all__ = ["HEURISTICS", "Board", "SearchState", "astar", "find_violations", "is_valid_solution"]
