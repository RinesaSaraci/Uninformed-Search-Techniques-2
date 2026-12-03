"""Single source of truth for the four problem modules.

The navigation (``app.py``) and the dashboard both read from ``MODULES``, so
adding or renaming a module only requires changing this file. ``ready`` is
switched to ``True`` once a module is implemented and tested.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleInfo:
    key: str            # stable identifier, also used as session-state namespace
    number: int
    title: str          # shown in navigation and headers
    technique: str      # AI technique used
    icon: str           # Streamlit material icon
    page: str           # page script path, relative to the project root
    summary: str        # short Albanian description for the dashboard
    ready: bool = False


MODULES: tuple[ModuleInfo, ...] = (
    ModuleInfo(
        key="nqueens",
        number=1,
        title="Blocked N-Queens",
        technique="A* Search",
        icon=":material/chess:",
        page="ui/pages/nqueens_page.py",
        summary="Vendosja e mbretëreshave në një tabelë me qeliza të bllokuara, "
        "duke përdorur kërkimin informativ A* me heuristikë.",
        ready=True,
    ),
    ModuleInfo(
        key="sat_seating",
        number=2,
        title="SAT – Party Seating",
        technique="Propositional SAT",
        icon=":material/table_restaurant:",
        page="ui/pages/sat_page.py",
        summary="Ulja e të ftuarve në tavolinë sipas kufizimeve, e koduar si "
        "formulë logjike në CNF dhe e zgjidhur me SAT solver.",
        ready=True,
    ),
    ModuleInfo(
        key="killer_sudoku",
        number=3,
        title="Killer Sudoku",
        technique="Constraint Programming",
        icon=":material/grid_on:",
        page="ui/pages/killer_sudoku_page.py",
        summary="Sudoku me kafaze shumash, i modeluar me variabla, domene dhe "
        "kufizime, i zgjidhur me propagim dhe kërkim.",
    ),
    ModuleInfo(
        key="torso",
        number=4,
        title="Torso Decompositions",
        technique="Metaheuristics / Local Search",
        icon=":material/hub:",
        page="ui/pages/torso_page.py",
        summary="Dekompozimi i grafeve i optimizuar me metaheuristika dhe "
        "kërkim lokal.",
    ),
)


def get_module(key: str) -> ModuleInfo:
    for module in MODULES:
        if module.key == key:
            return module
    raise KeyError(key)
