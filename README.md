# AI Algorithms – Interactive Problem Solver

A university project for the **Artificial Intelligence** course. An interactive Streamlit app solves four
problems, each with a different AI technique.

> **Language:** the user interface, the in-app explanations and the module reports in `docs/` are written in
> **Albanian**. Code, comments and this README are in English.

| # | Problem | Technique | Report (Albanian) |
|---|---------|-----------|-------------------|
| 1 | Blocked N-Queens | A* search with 3 heuristics plus 1 proposed admissible heuristic | [nqueens_report.md](docs/nqueens_report.md) |
| 2 | SAT – Party Seating | SAT formula in CNF, solved with PySAT | [sat_report.md](docs/sat_report.md) |
| 3 | Killer Sudoku | CSP: backtracking, MRV, Degree, LCV, Forward Checking, constraint propagation | [killer_sudoku_report.md](docs/killer_sudoku_report.md) |
| 4 | Torso Decompositions (ESA SpOC-3) | Metaheuristics: Hill Climbing, Simulated Annealing, Tabu Search, Genetic Algorithm | [torso_report.md](docs/torso_report.md) |

## Installation and running

Requires **Python 3.14**. The versions in `requirements.txt` are the exact versions the project was
tested with. A fresh install in a new environment passes all tests.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
pytest                            # run the tests
```

## Architecture

```
app.py                      Entry point: page config, theme, navigation
ai_solver/                  Algorithm logic – pure Python, no Streamlit
  common/                   SolverResult, Status, Timer, TraceRecorder, Budget, seeded RNG
  nqueens/                  Module 1 – A*
  sat_seating/              Module 2 – CNF encoding and SAT solving
  killer_sudoku/            Module 3 – constraint programming
  torso/                    Module 4 – metaheuristics
ui/                         User interface
  registry.py               List of modules (single source for the navigation and the dashboard)
  components.py             Shared components: header, theory tabs, buttons,
                            results/statistics, step viewer
  state.py                  Per-module namespaced session_state
  theme.py                  CSS styling
  content/                  Albanian explanatory texts for each page
  pages/                    One page per module + dashboard
tests/                      pytest: shared core, page smoke tests, module tests
scripts/                    Experiment scripts (nqueens_, sat_, killer_, torso_benchmark.py)
docs/                       Module reports (Albanian)
data/spoc3_torso/           Official SpOC-3 instances (GPL-3.0, ESA ACT)
.streamlit/config.toml      Streamlit theme
```

### Design principles

- **`ai_solver` never imports Streamlit.** Every algorithm is tested with pytest and can be used
  outside the app.
- **Every solver returns a `SolverResult`** with `status`, `solution`, `objective`, `stats` (real
  counters), `elapsed_s`, `trace` and `params` (for reproducibility). The UI therefore shows results
  the same way for all four problems.
- **`Status` separates guarantees:** `OPTIMAL` and `INFEASIBLE` are used only when the algorithm proves
  them; otherwise the status is `FEASIBLE` or `LIMIT_REACHED`.
- **Reproducibility:** every random generation takes a `seed` (`make_rng`).
- **Modules are independent:** each one has its own package, page, session-state namespace and tests.

### Adding a new module

1. Implement the logic in `ai_solver/<module>/`, returning a `SolverResult`.
2. Create the page `ui/pages/<module>_page.py` using the components in `ui/components.py`.
3. Add tests in `tests/test_<module>.py`, including cases with no solution.
4. Register the module in `ui/registry.py`; it then appears in the sidebar and on the dashboard.
