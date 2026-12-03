"""Quick necessary-condition checks, independent of the SAT solver.

They are *not* the solving method: passing them does not imply SAT. They
only give the user an immediate, human-readable reason for some UNSAT
cases, and explain instances on which a CDCL solver may need long (e.g.
pigeonhole-like counting arguments, which are hard for resolution).
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import SeatingInstance


@dataclass
class Diagnostic:
    ok: bool
    title: str
    detail: str


def together_groups(inst: SeatingInstance) -> list[list[int]]:
    """Connected components of the 'together' graph (union-find)."""
    parent = {g.id: g.id for g in inst.guests}

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in inst.together:
        parent[find(a)] = find(b)
    groups: dict[int, list[int]] = {}
    for g in inst.guests:
        groups.setdefault(find(g.id), []).append(g.id)
    return sorted((sorted(v) for v in groups.values() if len(v) > 1), key=len, reverse=True)


def diagnose(inst: SeatingInstance) -> list[Diagnostic]:
    T, C, D = inst.tables, inst.capacity, inst.max_diff
    lo, hi = inst.men_bounds()
    out = []
    G = inst.n_guests
    out.append(Diagnostic(G == T * C, "Numri i mysafirëve = tavolina × karrige",
                          f"{G} mysafirë, {T} × {C} = {T * C} vende."
                          + ("" if G == T * C else " Kufizimet (1) dhe (2) japin Σ = G dhe Σ = T·C njëkohësisht.")))
    m = len(inst.men)
    out.append(Diagnostic(T * lo <= m <= T * hi, "Numri total i meshkujve është i arritshëm",
                          f"Çdo tavolinë e plotë lejon {lo}–{hi} meshkuj → gjithsej {T * lo}–{T * hi}; ka {m}."))
    gid = {g.id: g for g in inst.guests}
    groups = together_groups(inst)
    big = [g for g in groups if len(g) > C]
    out.append(Diagnostic(not big, f"Grupet 'bashkë' kanë ≤ {C} anëtarë",
                          f"Grupi më i madh: {len(groups[0]) if groups else 1} mysafirë."
                          + (f" Grupi {big[0][:12]} nuk nxë në një tavolinë." if big else "")))
    bad_gender = [g for g in groups if sum(gid[i].gender == "M" for i in g) > hi
                  or sum(gid[i].gender == "F" for i in g) > C - lo]
    out.append(Diagnostic(not bad_gender, "Grupet 'bashkë' respektojnë balancën gjinore",
                          f"Një tavolinë lejon maksimumi {hi} M dhe {C - lo} F."
                          + (f" Grupi {bad_gender[0]} e kalon këtë." if bad_gender else "")))
    comp = {i: k for k, g in enumerate(groups) for i in g}
    clash = [p for p in inst.incompatible if p[0] in comp and comp.get(p[0]) == comp.get(p[1])]
    out.append(Diagnostic(not clash, "Asnjë çift i papajtueshëm brenda një grupi 'bashkë'",
                          "Në rregull." if not clash else
                          f"#{clash[0][0]} dhe #{clash[0][1]} janë të lidhur me zinxhir 'bashkë' por janë të papajtueshëm."))
    return out
