"""Single source of truth for the four problem modules.

The navigation (``app.py``) and the dashboard both read from ``MODULES``, so
adding or renaming a module only requires changing this file.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleInfo:
    key: str                        # stable identifier, also used as session-state namespace
    number: int
    title: str                      # shown in navigation and headers
    technique: str                  # main AI technique (header badge)
    icon: str                       # Streamlit material icon
    page: str                       # page script path, relative to the project root
    summary: str                    # short Albanian description for the dashboard
    methods: tuple[str, ...] = ()   # techniques shown as badges on the dashboard
    features: tuple[str, ...] = ()  # what the user can do on the page


MODULES: tuple[ModuleInfo, ...] = (
    ModuleInfo(
        key="nqueens",
        number=1,
        title="Blocked N-Queens",
        technique="A* Search",
        icon=":material/chess:",
        page="ui/pages/nqueens_page.py",
        summary="N mbretëresha në një tabelë N × N me qeliza të bllokuara, pa u sulmuar njëra-tjetrën – "
        "ose vërtetimi që kjo është e pamundur.",
        methods=("A*", "4 heuristika", "Heuristikë admissible"),
        features=("Tabelë interaktive për qelizat e bllokuara",
                  "Krahasim i heuristikave dhe analizë e admissibility kundrejt h*",
                  "Kërkimi A* hap pas hapi"),
    ),
    ModuleInfo(
        key="sat_seating",
        number=2,
        title="SAT – Party Seating",
        technique="SAT (CNF)",
        icon=":material/table_restaurant:",
        page="ui/pages/sat_page.py",
        summary="100 mysafirë në 10 tavolina me nga 10 karrige, me çifte të papajtueshme, çifte që rrinë "
        "bashkë dhe balancë gjinore ±3.",
        methods=("Formulë CNF", "Sequential counter", "PySAT"),
        features=("Menaxhim i mysafirëve, gjinisë dhe çifteve",
                  "Vendosja vizuale në 10 tavolina dhe verifikimi i kufizimeve",
                  "Shpjegim i UNSAT me unsat core"),
    ),
    ModuleInfo(
        key="killer_sudoku",
        number=3,
        title="Killer Sudoku",
        technique="Constraint Satisfaction (CSP)",
        icon=":material/grid_on:",
        page="ui/pages/killer_sudoku_page.py",
        summary="Sudoku 9 × 9 me kafaze shumash, i modeluar me variabla, domene dhe kufizime dhe i zgjidhur "
        "me backtracking dhe inferencë.",
        methods=("Backtracking", "MRV · Degree · LCV", "Forward Checking", "Propagim"),
        features=("Ndërtim i kafazeve dhe numrave fillestarë",
                  "Hapat e kërkimit: domene, eliminime, backtracking",
                  "Krahasim i 7 strategjive CSP"),
    ),
    ModuleInfo(
        key="torso",
        number=4,
        title="Torso Decompositions",
        technique="Metaheuristika / Local Search",
        icon=":material/hub:",
        page="ui/pages/torso_page.py",
        summary="Sfida ESA SpOC-3: renditje e nyjeve të grafit dhe prag që japin torso të madhe me gjerësi të "
        "vogël, e vlerësuar me hypervolume.",
        methods=("Hill Climbing", "Simulated Annealing", "Tabu Search", "Genetic Algorithm"),
        features=("Instancat zyrtare easy / medium / hard dhe ngarkim .gr",
                  "Konvergjenca, fronti Pareto dhe eksport në formatin zyrtar",
                  "Krahasim i algoritmeve me disa seed-e"),
    ),
)


def get_module(key: str) -> ModuleInfo:
    for module in MODULES:
        if module.key == key:
            return module
    raise KeyError(key)
