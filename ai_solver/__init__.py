"""Core algorithm package (pure Python, no Streamlit imports).

Sub-packages:
    common         - result types, timing, tracing, budgets
    nqueens        - Blocked N-Queens solved with A* search
    sat_seating    - Party seating encoded to SAT and solved with a SAT solver
    killer_sudoku  - Killer Sudoku solved with constraint programming
    torso          - Torso decompositions optimised with metaheuristics

Keeping this package free of UI code makes every algorithm testable with
pytest and reusable outside the Streamlit app.
"""
