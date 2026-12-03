"""Party seating problem encoded as propositional SAT.

Planned files (to be implemented from the module specification):
    model.py       - guests, seats, table layout, relations (friends/enemies, ...)
    encoder.py     - translation of the instance into CNF clauses (DIMACS export)
    solver.py      - SAT solving procedure returning ai_solver.common.SolverResult
    decoder.py     - CNF model -> seating plan, independent solution verification
    generator.py   - reproducible instance generation (seeded)
"""
