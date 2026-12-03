"""Problem model for Blocked N-Queens.

Definition (ASP Competition 2009, KU Leuven): an N x N board and N queens.
Some squares are blocked and cannot hold a queen. Two queens conflict when
they share a row, a column or a diagonal. A solution places all N queens on
non-blocked squares without conflicts. Blocked squares do *not* interrupt a
line of attack - they only forbid placement.

Search formulation used by A* (incremental, row by row):

* State      partial conflict-free placement of queens in rows 0..k-1,
             stored as ``cols`` (cols[r] = column of the queen in row r)
             plus three bitmasks (used columns, both diagonal families).
* Initial    empty placement (k = 0).
* Actions    place a queen in row k on a column c that is not blocked and
             not attacked by the queens already placed.
* Successor  the placement extended with (k, c).
* Goal test  k == N (all queens placed; conflict-freeness is an invariant).
* Cost       1 per placed queen, hence g(n) = k and every solution costs N.

Fixing the order of rows is a symmetry-breaking choice: each partial
placement is reached by exactly one path, so the search graph is a tree.

Coordinates are 0-based internally; the ASP text format is 1-based.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Iterator, NamedTuple

Cell = tuple[int, int]  # (row, col), 0-based

MAX_N = 20


class SearchState(NamedTuple):
    """Search node payload. Bitmasks make attack tests O(1).

    colmask bit c         -> column c is used
    d1 bit (r + c)        -> "/" diagonal of (r, c) is used
    d2 bit (c - r + N-1)  -> "\\" diagonal of (r, c) is used
    """

    cols: tuple[int, ...]
    colmask: int = 0
    d1: int = 0
    d2: int = 0

    @property
    def k(self) -> int:
        return len(self.cols)

    def queens(self) -> list[Cell]:
        return [(r, c) for r, c in enumerate(self.cols)]


EMPTY_STATE = SearchState(())


@dataclass(frozen=True)
class Board:
    """An N x N board with a set of blocked cells (immutable)."""

    n: int
    blocked: frozenset[Cell] = frozenset()

    def __post_init__(self) -> None:
        if not 1 <= self.n <= MAX_N:
            raise ValueError(f"N must be between 1 and {MAX_N}, got {self.n}")
        for r, c in self.blocked:
            if not (0 <= r < self.n and 0 <= c < self.n):
                raise ValueError(f"blocked cell {(r, c)} is outside a {self.n}x{self.n} board")
        # Per-row bitmask of blocked columns, precomputed once.
        rows = [0] * self.n
        for r, c in self.blocked:
            rows[r] |= 1 << c
        object.__setattr__(self, "_blocked_rows", tuple(rows))
        object.__setattr__(self, "_full", (1 << self.n) - 1)

    # ----------------------------------------------------------------- basics
    @property
    def full_mask(self) -> int:
        return self._full  # type: ignore[attr-defined]

    def blocked_row_mask(self, r: int) -> int:
        return self._blocked_rows[r]  # type: ignore[attr-defined]

    def is_blocked(self, r: int, c: int) -> bool:
        return (r, c) in self.blocked

    def toggled(self, cell: Cell) -> "Board":
        """Return a copy with ``cell`` blocked/unblocked."""
        return Board(self.n, self.blocked ^ {cell})

    def resized(self, n: int) -> "Board":
        """Return a board of size ``n`` keeping the blocked cells that still fit."""
        return Board(n, frozenset((r, c) for r, c in self.blocked if r < n and c < n))

    # ----------------------------------------------------------- state logic
    def available_mask(self, state: SearchState, r: int) -> int:
        """Bitmask of columns in row ``r`` that are free and not attacked."""
        attacked = state.colmask | (state.d1 >> r) | (state.d2 >> (self.n - 1 - r))
        return self.full_mask & ~self.blocked_row_mask(r) & ~attacked

    def remaining_available(self, state: SearchState) -> list[int]:
        """Availability masks of all rows that still need a queen."""
        return [self.available_mask(state, r) for r in range(state.k, self.n)]

    def place(self, state: SearchState, c: int) -> SearchState:
        """Successor function: put a queen in row ``state.k``, column ``c``."""
        r = state.k
        return SearchState(
            state.cols + (c,),
            state.colmask | (1 << c),
            state.d1 | (1 << (r + c)),
            state.d2 | (1 << (c - r + self.n - 1)),
        )

    def successors(self, state: SearchState) -> Iterator[tuple[int, SearchState]]:
        """Yield (column, child) for every legal action, left to right."""
        if state.k >= self.n:
            return
        mask = self.available_mask(state, state.k)
        while mask:
            low = mask & -mask
            c = low.bit_length() - 1
            mask ^= low
            yield c, self.place(state, c)

    def is_goal(self, state: SearchState) -> bool:
        return state.k == self.n

    # ------------------------------------------------------------ ASP format
    @classmethod
    def from_asp(cls, text: str) -> "Board":
        """Parse ``num(1). ... num(N). block(i,j).`` (1-based) facts."""
        nums = [int(x) for x in re.findall(r"num\(\s*(\d+)\s*\)", text)]
        blocks = [(int(a) - 1, int(b) - 1)
                  for a, b in re.findall(r"block\(\s*(\d+)\s*,\s*(\d+)\s*\)", text)]
        if not nums:
            raise ValueError("no num(...) facts found")
        return cls(max(nums), frozenset(blocks))

    def to_asp(self) -> str:
        nums = " ".join(f"num({i})." for i in range(1, self.n + 1))
        blocks = " ".join(f"block({r + 1},{c + 1})." for r, c in sorted(self.blocked))
        return f"{nums}\n{blocks}".strip()


def queens_to_asp(queens: Iterable[Cell]) -> str:
    return " ".join(f"queen({r + 1},{c + 1})." for r, c in sorted(queens))


def find_violations(board: Board, queens: Iterable[Cell]) -> list[str]:
    """Independent solution checker (does not reuse the search bitmasks).

    Returns a list of human-readable violations; an empty list means the
    placement is a valid solution of the Blocked N-Queens instance.
    """
    qs = list(queens)
    problems: list[str] = []
    if len(qs) != board.n:
        problems.append(f"expected {board.n} queens, found {len(qs)}")
    for r, c in qs:
        if not (0 <= r < board.n and 0 <= c < board.n):
            problems.append(f"queen {(r, c)} is outside the board")
        elif board.is_blocked(r, c):
            problems.append(f"queen {(r, c)} is on a blocked cell")
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)):
            (r1, c1), (r2, c2) = qs[i], qs[j]
            if r1 == r2 or c1 == c2 or abs(r1 - r2) == abs(c1 - c2):
                problems.append(f"queens {qs[i]} and {qs[j]} attack each other")
    return problems


def is_valid_solution(board: Board, queens: Iterable[Cell]) -> bool:
    return not find_violations(board, queens)


def iter_bits(mask: int) -> Iterator[int]:
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low
