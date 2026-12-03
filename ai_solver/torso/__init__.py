"""SpOC-3 Torso Decompositions (ESA ACT, GECCO 2024) optimised with metaheuristics.

    model.py          official problem: .gr parsing, elimination, objectives, hypervolume,
                      exact best-20-subset selection, submission JSON import/export
    instances.py      official instances (easy/medium/hard) and the README example
    construct.py      initial permutations (random, min-degree)
    metaheuristics.py Hill Climbing, Simulated Annealing, Tabu Search, Genetic Algorithm
    experiments.py    repeated runs over seeds and summary statistics
"""

from .metaheuristics import ALGORITHMS, optimize
from .model import Graph, TorsoSolution, eliminate, fitness, hypervolume, parse_gr

__all__ = ["ALGORITHMS", "Graph", "TorsoSolution", "eliminate", "fitness", "hypervolume", "optimize", "parse_gr"]
