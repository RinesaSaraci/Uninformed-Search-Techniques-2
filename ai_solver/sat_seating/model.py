"""Party seating instance and an independent solution checker.

Problem: G guests, T tables with exactly C seats each.
    1. every guest sits at exactly one table
    2. every table has exactly C guests
    3. incompatible pairs never share a table
    4. "together" pairs always share a table
    5. at every table |#men - #women| <= D

Default instance: G = 100, T = 10, C = 10, D = 3.
The checker below works on the instance only; it never looks at the CNF,
so it is an independent confirmation of what the SAT solver returned.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Gender = Literal["M", "F"]
Pair = tuple[int, int]          # guest ids, stored with a < b


def norm_pair(a: int, b: int) -> Pair:
    return (a, b) if a < b else (b, a)


@dataclass(frozen=True)
class Guest:
    id: int
    name: str
    gender: Gender

    @property
    def label(self) -> str:
        return f"#{self.id} {self.name} ({self.gender})"


@dataclass
class SeatingInstance:
    guests: list[Guest]
    tables: int = 10
    capacity: int = 10
    max_diff: int = 3
    incompatible: set[Pair] = field(default_factory=set)
    together: set[Pair] = field(default_factory=set)

    def __post_init__(self) -> None:
        if self.tables < 1 or self.capacity < 1 or self.max_diff < 0:
            raise ValueError("tables and capacity must be >= 1, max_diff >= 0")
        ids = [g.id for g in self.guests]
        if len(set(ids)) != len(ids):
            raise ValueError("guest ids must be unique")
        known = set(ids)
        for kind, pairs in (("incompatible", self.incompatible), ("together", self.together)):
            for a, b in pairs:
                if a == b:
                    raise ValueError(f"{kind} pair ({a}, {b}) uses the same guest twice")
                if a not in known or b not in known:
                    raise ValueError(f"{kind} pair ({a}, {b}) references an unknown guest")
        self.incompatible = {norm_pair(*p) for p in self.incompatible}
        self.together = {norm_pair(*p) for p in self.together}

    # ------------------------------------------------------------- helpers
    @property
    def n_guests(self) -> int:
        return len(self.guests)

    @property
    def men(self) -> list[Guest]:
        return [g for g in self.guests if g.gender == "M"]

    @property
    def women(self) -> list[Guest]:
        return [g for g in self.guests if g.gender == "F"]

    def guest(self, gid: int) -> Guest:
        for g in self.guests:
            if g.id == gid:
                return g
        raise KeyError(gid)

    def men_bounds(self) -> tuple[int, int]:
        """Allowed number of men per full table: |m - (C - m)| <= D  <=>  L <= m <= U."""
        lo = max(0, -(-(self.capacity - self.max_diff) // 2))   # ceil((C - D) / 2)
        hi = min(self.capacity, (self.capacity + self.max_diff) // 2)
        return lo, hi


Seating = dict[int, int]  # guest id -> table index (0-based)


@dataclass
class CheckLine:
    constraint: str
    ok: bool
    checked: int
    detail: str = ""


def verify_seating(inst: SeatingInstance, seating: Seating) -> list[CheckLine]:
    """Check all five constraints directly on the seating plan."""
    lines: list[CheckLine] = []
    T = inst.tables
    ids = [g.id for g in inst.guests]

    missing = [i for i in ids if i not in seating]
    bad = [i for i in ids if i in seating and not 0 <= seating[i] < T]
    lines.append(CheckLine("1. Çdo mysafir në saktësisht një tavolinë",
                           not missing and not bad and len(seating) == len(ids), len(ids),
                           f"pa vend: {missing[:5]}" if missing else (f"tavolinë e pavlefshme: {bad[:5]}" if bad else "")))

    counts = [0] * T
    men = [0] * T
    for g in inst.guests:
        t = seating.get(g.id)
        if t is not None and 0 <= t < T:
            counts[t] += 1
            men[t] += g.gender == "M"
    wrong = [t + 1 for t in range(T) if counts[t] != inst.capacity]
    lines.append(CheckLine(f"2. Çdo tavolinë ka saktësisht {inst.capacity} mysafirë", not wrong, T,
                           f"tavolinat {wrong}" if wrong else ""))

    clash = [p for p in inst.incompatible if seating.get(p[0]) == seating.get(p[1])]
    lines.append(CheckLine("3. Çiftet e papajtueshme në tavolina të ndryshme", not clash,
                           len(inst.incompatible), f"shkelje: {sorted(clash)[:5]}" if clash else ""))

    apart = [p for p in inst.together if seating.get(p[0]) != seating.get(p[1])]
    lines.append(CheckLine("4. Çiftet 'bashkë' në të njëjtën tavolinë", not apart,
                           len(inst.together), f"shkelje: {sorted(apart)[:5]}" if apart else ""))

    diff = [t + 1 for t in range(T) if abs(men[t] - (counts[t] - men[t])) > inst.max_diff]
    lines.append(CheckLine(f"5. |meshkuj − femra| ≤ {inst.max_diff} në çdo tavolinë", not diff, T,
                           f"tavolinat {diff}" if diff else ""))
    return lines


def table_summary(inst: SeatingInstance, seating: Seating) -> list[dict]:
    rows = []
    for t in range(inst.tables):
        at = [g for g in inst.guests if seating.get(g.id) == t]
        m = sum(g.gender == "M" for g in at)
        rows.append({"table": t, "guests": at, "count": len(at), "men": m,
                     "women": len(at) - m, "diff": abs(2 * m - len(at))})
    return rows
