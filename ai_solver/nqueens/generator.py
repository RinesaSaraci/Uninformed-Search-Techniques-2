"""Reproducible instance generation and preset examples for Blocked N-Queens."""

from __future__ import annotations

from dataclasses import dataclass

from ai_solver.common import make_rng

from .model import Board, Cell


def random_queens_solution(n: int, seed: int | None) -> list[Cell] | None:
    """A random conflict-free placement of n queens, or None if none exists.

    Used *only* to generate guaranteed-solvable instances (the cells of this
    placement are never blocked). Randomised backtracking with shuffled
    column order; it is a generator utility, not part of the A* solver.
    """
    rng = make_rng(seed)
    cols: list[int] = []
    used_c, used_d1, used_d2 = set(), set(), set()

    def place(r: int) -> bool:
        if r == n:
            return True
        order = list(range(n))
        rng.shuffle(order)
        for c in order:
            if c in used_c or (r + c) in used_d1 or (r - c) in used_d2:
                continue
            cols.append(c); used_c.add(c); used_d1.add(r + c); used_d2.add(r - c)
            if place(r + 1):
                return True
            cols.pop(); used_c.discard(c); used_d1.discard(r + c); used_d2.discard(r - c)
        return False

    return [(r, c) for r, c in enumerate(cols)] if place(0) else None


def random_board(n: int, density: float, seed: int | None, ensure_solvable: bool = True) -> Board:
    """Block about ``density * n^2`` random cells.

    With ``ensure_solvable`` a hidden random solution is generated first and
    its cells are never blocked, so the instance is guaranteed to be solvable
    (when n has any solution at all, i.e. n not in {2, 3}).
    """
    if not 0.0 <= density <= 1.0:
        raise ValueError("density must be in [0, 1]")
    rng = make_rng(seed)
    protected: set[Cell] = set()
    if ensure_solvable:
        sol = random_queens_solution(n, rng.randrange(2**31))
        protected = set(sol or [])
    candidates = [(r, c) for r in range(n) for c in range(n) if (r, c) not in protected]
    k = min(len(candidates), round(density * n * n))
    return Board(n, frozenset(rng.sample(candidates, k)))


@dataclass(frozen=True)
class Preset:
    key: str
    label: str
    board: Board
    note: str


def _b(n: int, cells: list[Cell]) -> Board:
    return Board(n, frozenset(cells))


PRESETS: tuple[Preset, ...] = (
    Preset("asp_example", "Shembulli zyrtar ASP (N = 4)",
           _b(4, [(0, 0), (1, 1), (3, 2)]),
           "Instanca nga faqja e ASP Competition: block(1,1), block(2,2), block(4,3)."),
    Preset("empty8", "8 × 8 pa qeliza të bllokuara", Board(8),
           "Problemi klasik i 8 mbretëreshave."),
    Preset("random10", "10 × 10 me qeliza të bllokuara (seed 7)",
           random_board(10, 0.2, seed=7, ensure_solvable=True),
           "20% e qelizave të bllokuara; zgjidhja garantohet nga gjeneratori."),
    Preset("unsat3", "3 × 3 pa zgjidhje", Board(3),
           "Për N = 3 nuk ekziston asnjë zgjidhje edhe pa qeliza të bllokuara."),
    Preset("unsat4_hidden", "4 × 4 pa zgjidhje (2 qeliza)",
           _b(4, [(0, 1), (0, 2)]),
           "Bllokohen pikërisht qelizat e rreshtit 1 që përdorin dy zgjidhjet e vetme të 4×4. "
           "Çdo rresht dhe kolonë ka ende qeliza të lira."),
    Preset("unsat6_hidden", "6 × 6 pa zgjidhje (4 qeliza)",
           _b(6, [(0, 1), (1, 5), (2, 4), (3, 5)]),
           "Secila nga katër zgjidhjet e 6×6 humbet një qelizë. Asnjë relaksim i thjeshtë nuk e zbulon."),
    Preset("unsat8_column", "8 × 8 pa zgjidhje (kolonë e bllokuar)",
           _b(8, [(r, 3) for r in range(8)]),
           "Kolona 4 është plotësisht e bllokuar: çdo rresht ka qeliza të lira, por 8 mbretëresha "
           "nuk mund të zënë 8 kolona të ndryshme."),
)


def get_preset(key: str) -> Preset:
    for p in PRESETS:
        if p.key == key:
            return p
    raise KeyError(key)
