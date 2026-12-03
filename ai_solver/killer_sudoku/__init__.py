"""Killer Sudoku solved as a CSP (own implementation).

    model.py      variables/domains/constraints, parsing, validation, verification
    csp.py        backtracking + MRV / Degree / LCV + Forward Checking / propagation
    generator.py  random puzzles with solver-verified unique solutions
    examples.py   fixed example configurations (generated and verified by this project)
"""

from .csp import COMPARISON_CONFIGS, CSPConfig, solve
from .model import Cage, KillerPuzzle, is_valid_solution, validate, verify_solution

__all__ = ["COMPARISON_CONFIGS", "CSPConfig", "Cage", "KillerPuzzle", "is_valid_solution", "solve",
           "validate", "verify_solution"]
