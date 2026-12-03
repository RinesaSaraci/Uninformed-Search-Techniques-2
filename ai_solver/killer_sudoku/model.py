"""Killer Sudoku model: geometry, cages, parsing, validation and verification.

CSP view
    Variables   X_i for the 81 cells, i = 9 r + c (0-based)
    Domains     D_i = {1, ..., 9}  (a given fixes D_i = {v})
    Constraints AllDifferent on 9 rows, 9 columns and 9 boxes (27 units);
                for every cage K with target s:  sum_{i in K} X_i = s  and
                AllDifferent(K); every cell belongs to at most one cage.

Domains are stored as 10-bit masks: bit v set <=> value v allowed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

N = 9
CELLS = range(81)
ALL = sum(1 << v for v in range(1, 10))          # 0b1111111110


def rc(i: int) -> tuple[int, int]:
    return divmod(i, 9)


def name(i: int) -> str:
    r, c = rc(i)
    return f"R{r + 1}C{c + 1}"


ROWS = [[9 * r + c for c in range(9)] for r in range(9)]
COLS = [[9 * r + c for r in range(9)] for c in range(9)]
BOXES = [[9 * (3 * br + dr) + 3 * bc + dc for dr in range(3) for dc in range(3)]
         for br in range(3) for bc in range(3)]
UNITS = ROWS + COLS + BOXES
UNITS_OF = [[u for u in UNITS if i in u] for i in CELLS]
PEERS = [frozenset(j for u in UNITS_OF[i] for j in u if j != i) for i in CELLS]   # 20 each


def bits(mask: int) -> list[int]:
    return [v for v in range(1, 10) if mask >> v & 1]


def min_sum(k: int) -> int:
    """Smallest sum of k distinct digits 1..9."""
    return k * (k + 1) // 2


def max_sum(k: int) -> int:
    """Largest sum of k distinct digits 1..9."""
    return sum(range(10 - k, 10))


@dataclass(frozen=True)
class Cage:
    cells: tuple[int, ...]
    total: int

    @property
    def anchor(self) -> int:
        """Top-left cell, where the sum is drawn."""
        return min(self.cells)

    def to_text(self) -> str:
        return f"{self.total}: " + " ".join(name(i) for i in sorted(self.cells))


@dataclass
class KillerPuzzle:
    cages: list[Cage] = field(default_factory=list)
    givens: dict[int, int] = field(default_factory=dict)     # cell -> value

    # --------------------------------------------------------------- helpers
    def cage_of(self) -> list[int | None]:
        owner: list[int | None] = [None] * 81
        for k, cage in enumerate(self.cages):
            for i in cage.cells:
                owner[i] = k
        return owner

    def covered(self) -> set[int]:
        return {i for c in self.cages for i in c.cells}

    def count_constraints(self) -> dict[str, int]:
        """Constraint counts in the global and in the binary formulation."""
        peer_pairs = {(i, j) for i in CELLS for j in PEERS[i] if i < j}
        cage_pairs = {(i, j) for c in self.cages for i in c.cells for j in c.cells if i < j}
        return {
            "alldiff_units": len(UNITS),
            "cage_sum": len(self.cages),
            "cage_alldiff": sum(1 for c in self.cages if len(c.cells) > 1),
            "binary_neq": len(peer_pairs | cage_pairs),
            "global_total": len(UNITS) + len(self.cages) + sum(1 for c in self.cages if len(c.cells) > 1),
        }

    # ------------------------------------------------------------ text format
    def cages_text(self) -> str:
        return "\n".join(c.to_text() for c in sorted(self.cages, key=lambda c: c.anchor))

    def givens_text(self) -> str:
        return "".join(str(self.givens.get(i, ".")) for i in CELLS)

    @classmethod
    def from_text(cls, cages_text: str, givens_text: str = "") -> "KillerPuzzle":
        """Cages: one per line, ``sum: R1C1 R1C2 ...`` (1-based). Givens: 81 chars, '.'/0 = empty."""
        cages = []
        for ln, line in enumerate(cages_text.strip().splitlines(), start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.fullmatch(r"(\d+)\s*:\s*(.+)", line)
            if not m:
                raise ValueError(f"rreshti {ln}: formati duhet të jetë 'shuma: R1C1 R1C2 ...'")
            cells = []
            for tok in m.group(2).split():
                t = re.fullmatch(r"[Rr](\d)[Cc](\d)", tok)
                if not t or not (1 <= int(t.group(1)) <= 9 and 1 <= int(t.group(2)) <= 9):
                    raise ValueError(f"rreshti {ln}: qelizë e pavlefshme '{tok}'")
                cells.append(9 * (int(t.group(1)) - 1) + int(t.group(2)) - 1)
            cages.append(Cage(tuple(cells), int(m.group(1))))
        g = re.sub(r"\s", "", givens_text)
        if g and len(g) != 81:
            raise ValueError(f"numrat fillestarë duhet të jenë 81 karaktere, u gjetën {len(g)}")
        givens = {i: int(ch) for i, ch in enumerate(g) if ch not in ".0"}
        if any(not 1 <= v <= 9 for v in givens.values()):
            raise ValueError("numrat fillestarë duhet të jenë 1–9")
        return cls(cages, givens)


@dataclass
class Issue:
    level: str          # "error" (structurally invalid) | "unsat" (provably no solution) | "warning"
    message: str


def validate(p: KillerPuzzle) -> list[Issue]:
    """Structural checks plus a few obvious contradictions (shown before solving)."""
    issues: list[Issue] = []
    seen: dict[int, int] = {}
    for k, cage in enumerate(p.cages):
        if not cage.cells:
            issues.append(Issue("error", f"Kafazi {k + 1} nuk ka qeliza."))
            continue
        if len(set(cage.cells)) != len(cage.cells):
            issues.append(Issue("error", f"Kafazi {k + 1} përmban të njëjtën qelizë dy herë."))
        for i in cage.cells:
            if i in seen and seen[i] != k:
                issues.append(Issue("error", f"Qeliza {name(i)} i përket dy kafazeve ({seen[i] + 1} dhe {k + 1})."))
            seen[i] = k
        n = len(set(cage.cells))
        if n > 9:
            issues.append(Issue("unsat", f"Kafazi {k + 1} ka {n} qeliza, por vetëm 9 shifra të ndryshme ekzistojnë."))
        elif not min_sum(n) <= cage.total <= max_sum(n):
            issues.append(Issue("unsat", f"Kafazi {k + 1} ({n} qeliza) ka shumën {cage.total}, por {n} shifra "
                                         f"të ndryshme japin vetëm {min_sum(n)}–{max_sum(n)}."))
        if not _connected(cage.cells):
            issues.append(Issue("warning", f"Kafazi {k + 1} nuk është i lidhur (qelizat nuk janë fqinje)."))
    for i, v in p.givens.items():
        for j in PEERS[i]:
            if j > i and p.givens.get(j) == v:
                issues.append(Issue("unsat", f"Numri {v} përsëritet te {name(i)} dhe {name(j)} (rresht/kolonë/kuti)."))
    owner = p.cage_of()
    for k, cage in enumerate(p.cages):
        vals = [p.givens[i] for i in cage.cells if i in p.givens]
        if len(vals) != len(set(vals)):
            issues.append(Issue("unsat", f"Kafazi {k + 1} ka numra fillestarë të përsëritur."))
        if sum(vals) > cage.total or (len(vals) == len(cage.cells) and sum(vals) != cage.total):
            issues.append(Issue("unsat", f"Numrat fillestarë në kafazin {k + 1} nuk përputhen me shumën {cage.total}."))
    uncovered = 81 - sum(1 for o in owner if o is not None)
    if p.cages and uncovered:
        issues.append(Issue("warning", f"{uncovered} qeliza nuk i përkasin asnjë kafazi (lejohet, por në Killer "
                                       "Sudoku standard çdo qelizë është në një kafaz)."))
    if p.cages and not uncovered and sum(c.total for c in p.cages) != 405:
        issues.append(Issue("unsat", f"Shuma e të gjitha kafazeve është {sum(c.total for c in p.cages)}, "
                                     "por 9 rreshta × 45 = 405."))
    return issues


def _connected(cells: tuple[int, ...]) -> bool:
    cs = set(cells)
    if not cs:
        return True
    stack, seen = [next(iter(cs))], set()
    while stack:
        i = stack.pop()
        if i in seen:
            continue
        seen.add(i)
        r, c = rc(i)
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            j = 9 * (r + dr) + c + dc
            if 0 <= r + dr < 9 and 0 <= c + dc < 9 and j in cs:
                stack.append(j)
    return seen == cs


def verify_solution(p: KillerPuzzle, grid: list[int]) -> list[tuple[str, bool, str]]:
    """Independent check of a filled grid against every Killer Sudoku rule."""
    out = []
    full = set(range(1, 10))
    ok_cells = len(grid) == 81 and all(1 <= v <= 9 for v in grid)
    out.append(("Çdo qelizë ka një vlerë 1–9", ok_cells, ""))
    for label, units in (("Rreshtat", ROWS), ("Kolonat", COLS), ("Kutitë 3×3", BOXES)):
        bad = [k + 1 for k, u in enumerate(units) if {grid[i] for i in u} != full]
        out.append((f"{label}: 1–9 pa përsëritje", not bad, f"gabim te {bad}" if bad else ""))
    bad_sum = [k + 1 for k, c in enumerate(p.cages) if sum(grid[i] for i in c.cells) != c.total]
    out.append(("Shuma e çdo kafazi", not bad_sum, f"kafazet {bad_sum}" if bad_sum else ""))
    bad_rep = [k + 1 for k, c in enumerate(p.cages) if len({grid[i] for i in c.cells}) != len(c.cells)]
    out.append(("Pa përsëritje brenda kafazit", not bad_rep, f"kafazet {bad_rep}" if bad_rep else ""))
    bad_g = [name(i) for i, v in p.givens.items() if grid[i] != v]
    out.append(("Numrat fillestarë të ruajtur", not bad_g, ", ".join(bad_g)))
    return out


def is_valid_solution(p: KillerPuzzle, grid: list[int]) -> bool:
    return all(ok for _, ok, _ in verify_solution(p, grid))
