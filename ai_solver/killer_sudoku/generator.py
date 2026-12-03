"""Reproducible Killer Sudoku generation with verified unique solutions.

1. A random valid Sudoku grid: the classic pattern grid transformed by
   validity-preserving symmetries (digit relabelling, row/column swaps inside
   bands/stacks, band/stack swaps, transposition).
2. A random partition into orthogonally connected cages of size 1..max_cage
   whose digits are distinct; cage sums are read off the grid.
3. Uniqueness: the CSP solver searches for two solutions. While a second
   solution exists, a cell where the two solutions differ is revealed as a
   given. The result is a puzzle whose unique solution is the generated grid.
"""

from __future__ import annotations

from ai_solver.common import make_rng

from .csp import CSPConfig, solve
from .model import Cage, KillerPuzzle, rc

FAST = CSPConfig("mrv_degree", "ascending", "propagation")


def random_grid(seed: int | None) -> list[int]:
    rng = make_rng(seed)
    base = [[(3 * (r % 3) + r // 3 + c) % 9 + 1 for c in range(9)] for r in range(9)]
    digits = list(range(1, 10))
    rng.shuffle(digits)

    def perm() -> list[int]:
        bands = [0, 1, 2]
        rng.shuffle(bands)
        out = []
        for b in bands:
            inner = [0, 1, 2]
            rng.shuffle(inner)
            out += [3 * b + x for x in inner]
        return out

    rows, cols = perm(), perm()
    g = [[digits[base[r][c] - 1] for c in cols] for r in rows]
    if rng.random() < 0.5:
        g = [list(x) for x in zip(*g)]
    return [g[r][c] for r in range(9) for c in range(9)]


def random_cages(grid: list[int], seed: int | None, max_cage: int = 4) -> list[Cage]:
    rng = make_rng(seed)
    free = set(range(81))
    cages = []
    while free:
        start = min(free) if rng.random() < 0.5 else rng.choice(sorted(free))
        target_size = rng.randint(1, max_cage) if rng.random() < 0.9 else rng.randint(2, max_cage + 1)
        cells, digits = [start], {grid[start]}
        free.discard(start)
        while len(cells) < target_size:
            frontier = []
            for i in cells:
                r, c = rc(i)
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    j = 9 * (r + dr) + c + dc
                    if 0 <= r + dr < 9 and 0 <= c + dc < 9 and j in free and grid[j] not in digits:
                        frontier.append(j)
            if not frontier:
                break
            j = rng.choice(sorted(set(frontier)))
            cells.append(j)
            digits.add(grid[j])
            free.discard(j)
        cages.append(Cage(tuple(sorted(cells)), sum(grid[i] for i in cells)))
    return cages


def generate(seed: int | None = 0, max_cage: int = 4, max_givens: int = 40,
             time_limit_s: float = 20.0) -> tuple[KillerPuzzle, list[int]]:
    """Return (puzzle, solution) with a solver-verified unique solution."""
    rng = make_rng(seed)
    grid = random_grid(rng.randrange(2**31))
    puzzle = KillerPuzzle(random_cages(grid, rng.randrange(2**31), max_cage), {})
    while True:
        res = solve(puzzle, FAST, max_solutions=2, time_limit_s=time_limit_s, trace_limit=0)
        if res.details.get("unique"):
            return puzzle, grid
        if len(puzzle.givens) >= max_givens:
            raise RuntimeError("could not reach a unique solution within the given budget")
        # reveal a cell where an alternative solution differs from the intended grid
        other = next((sol for sol in res.details.get("solutions", []) if sol != grid), None)
        candidates = [i for i in range(81) if i not in puzzle.givens and (other is None or other[i] != grid[i])]
        i = rng.choice(candidates or [i for i in range(81) if i not in puzzle.givens])
        puzzle.givens[i] = grid[i]
