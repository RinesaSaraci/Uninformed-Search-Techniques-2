"""Heuristic functions h(n) for A* on Blocked N-Queens.

Notation: N = board size, k = queens already placed (rows 0..k-1),
R = {k, ..., N-1} the rows still empty, a_r = number of available
(non-blocked, non-attacked) cells in row r for r in R.

True remaining cost: every action costs 1 and a goal needs N queens, so

    h*(n) = N - k   if the partial placement n can be completed,
    h*(n) = inf     otherwise (dead end).

A heuristic is admissible iff h(n) <= h*(n) for every n. Returning ``inf``
is therefore admissible *only* on genuine dead ends, and on a completable
state any admissible h must satisfy h(n) <= N - k.

    H1  remaining queens      N - k                         admissible, consistent
    H2  unavailable cells     sum_r (N - a_r)               NOT admissible
    H3  most constrained row  (N - k) + (N - min_r a_r)     NOT admissible
    H4  matching relaxation   N - k, or inf if no perfect   admissible, consistent
        (proposed)            row->column matching exists

Proofs and counter-examples are documented in the UI and in
``docs/nqueens_report.md``; ``analysis.check_heuristic`` verifies them
empirically against the exact h* on small boards.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from .model import Board, SearchState

HeuristicFn = Callable[[Board, SearchState], float]
INF = math.inf


def h_remaining(board: Board, state: SearchState) -> float:
    """H1: number of queens still to place."""
    return board.n - state.k


def h_unavailable(board: Board, state: SearchState) -> float:
    """H2: total unavailable (blocked or attacked) cells in the empty rows.

    Intuition (least-constraining value): a placement that destroys many
    options in future rows is more likely to lead to a dead end.
    """
    n = board.n
    return float(sum(n - a.bit_count() for a in board.remaining_available(state)))


def h_most_constrained(board: Board, state: SearchState) -> float:
    """H3: remaining queens plus the scarcity of the tightest empty row.

    Intuition (fail-first / MRV): a state whose most constrained row has few
    options is risky. A row with no option at all is a proven dead end (inf).
    """
    avail = board.remaining_available(state)
    if not avail:
        return 0.0
    tightest = min(a.bit_count() for a in avail)
    if tightest == 0:
        return INF
    return float((board.n - state.k) + (board.n - tightest))


def has_perfect_matching(row_masks: list[int], n: int) -> bool:
    """Can every row be assigned a distinct column inside its mask?

    Kuhn's augmenting-path algorithm on the bipartite graph rows x columns,
    O(|R| * |E|). Rows are processed most-constrained first (faster failure).
    """
    match_of_col = [-1] * n
    rows = sorted(range(len(row_masks)), key=lambda i: row_masks[i].bit_count())

    def augment(i: int, seen: list[int]) -> bool:
        mask = row_masks[i] & ~seen[0]
        while mask:
            low = mask & -mask
            c = low.bit_length() - 1
            mask ^= low
            seen[0] |= low
            if match_of_col[c] == -1 or augment(match_of_col[c], seen):
                match_of_col[c] = i
                return True
        return False

    return all(augment(i, [0]) for i in rows)


def h_matching(board: Board, state: SearchState) -> float:
    """H4 (proposed): N - k unless a relaxation proves the state is a dead end.

    Relaxation: drop the diagonal constraints *between future queens* (keep
    blocked cells and attacks from already placed queens). The remaining
    queens then need distinct rows and distinct columns on available cells,
    i.e. a perfect matching rows -> columns. If none exists (Hall's condition
    fails), no completion exists and h* = inf.
    """
    avail = board.remaining_available(state)
    if any(a == 0 for a in avail):          # cheap special case of Hall's condition
        return INF
    if not has_perfect_matching(avail, board.n):
        return INF
    return float(board.n - state.k)


@dataclass(frozen=True)
class HeuristicInfo:
    key: str
    code: str
    name: str            # Albanian display name
    formula: str         # LaTeX
    fn: HeuristicFn
    admissible: bool     # proved in the docs (and checked empirically in tests)
    consistent: bool


HEURISTICS: dict[str, HeuristicInfo] = {
    h.key: h
    for h in (
        HeuristicInfo("remaining", "H1", "Mbretëreshat e mbetura",
                      r"h_1(n) = N - k", h_remaining, True, True),
        HeuristicInfo("unavailable", "H2", "Qelizat e padisponueshme",
                      r"h_2(n) = \sum_{r=k}^{N-1} (N - a_r)", h_unavailable, False, False),
        HeuristicInfo("most_constrained", "H3", "Rreshti më i kufizuar",
                      r"h_3(n) = (N-k) + \left(N - \min_{r \ge k} a_r\right)",
                      h_most_constrained, False, False),
        HeuristicInfo("matching", "H4", "Relaksimi me përputhje (e propozuar)",
                      r"h_4(n) = \begin{cases} N-k & \text{nëse ekziston përputhje e plotë rresht} \to \text{kolonë} \\ \infty & \text{përndryshe} \end{cases}",
                      h_matching, True, True),
    )
}
