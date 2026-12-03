"""Party seating problem encoded as propositional SAT and solved with PySAT.

    model.py        guests, tables, pairs; independent solution checker
    cardinality.py  own bidirectional sequential counter + PySAT CardEnc wrappers
    encoder.py      instance -> CNF (named clause groups), DIMACS export, decoding
    solver.py       CDCL solving with selectors, time limit, UNSAT core extraction
    diagnostics.py  fast necessary-condition checks (explanations, not the solver)
    generator.py    reproducible instances and presets (SAT and UNSAT)
"""

from .encoder import encode
from .model import Guest, SeatingInstance, verify_seating
from .solver import solve_seating

__all__ = ["Guest", "SeatingInstance", "encode", "solve_seating", "verify_seating"]
