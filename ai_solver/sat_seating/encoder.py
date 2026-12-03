"""Translation of a SeatingInstance into CNF.

Primary variables: x(i, t) is true  <=>  guest i sits at table t.

    (1) at least one table      OR_t x(i,t)                         per guest
        at most one table       (not x(i,t) or not x(i,u)), t < u   pairwise
    (2) table capacity          sum_i x(i,t) = C                    cardinality
    (3) incompatible (a, b)     (not x(a,t) or not x(b,t))          per table
    (4) together (a, b)         x(a,t) <-> x(b,t):
                                (not x(a,t) or x(b,t)), (x(a,t) or not x(b,t))
    (5) gender                  |sum_{i in M} x(i,t) - sum_{i in F} x(i,t)| <= D

Two exact translations of (5):

* ``"bounds"`` (default) - because (2) forces every table to have exactly C
  guests, m - (C - m) in [-D, D]  <=>  ceil((C-D)/2) <= m <= floor((C+D)/2),
  a cardinality constraint over the men's variables only (smaller).
* ``"pb"`` - the general pseudo-Boolean form, independent of (2): with
  x = 1 - (not x),  sum_M x - sum_F x <= D  <=>  sum_M x + sum_F (not x) <= D + |F|
  and  >= -D  <=>  ... >= |F| - D, i.e. one cardinality constraint over the
  literals {x(i,t) : i in M} u {not x(i,t) : i in F}.

Each constraint instance is a named ``ClauseGroup`` so the UI can show how
much CNF every constraint produces and so an UNSAT core can be explained in
terms of the original constraints.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from pysat.formula import IDPool

from .cardinality import OWN, Clause, between, exactly_one_pairwise
from .model import SeatingInstance

KIND_LABELS = {
    "guest": "(1) Saktësisht një tavolinë për mysafir",
    "capacity": "(2) Kapaciteti i tavolinës",
    "incompatible": "(3) Çifte të papajtueshme",
    "together": "(4) Çifte që rrinë bashkë",
    "gender": "(5) Balanca gjinore",
}


@dataclass
class ClauseGroup:
    key: str            # unique, e.g. "capacity:3"
    kind: str           # one of KIND_LABELS
    label: str          # Albanian description of this constraint instance
    clauses: list[Clause]
    aux_vars: int = 0


@dataclass
class Encoding:
    instance: SeatingInstance
    pool: IDPool
    x: dict[tuple[int, int], int]           # (guest id, table) -> variable
    groups: list[ClauseGroup] = field(default_factory=list)
    encoding: str = OWN
    gender_mode: str = "bounds"

    @property
    def n_primary(self) -> int:
        return len(self.x)

    @property
    def n_vars(self) -> int:
        return self.pool.top

    @property
    def n_aux(self) -> int:
        return self.n_vars - self.n_primary

    @property
    def n_clauses(self) -> int:
        return sum(len(g.clauses) for g in self.groups)

    def clauses(self) -> list[Clause]:
        return [c for g in self.groups for c in g.clauses]

    def breakdown(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for g in self.groups:
            row = out.setdefault(g.kind, {"groups": 0, "clauses": 0, "aux_vars": 0})
            row["groups"] += 1
            row["clauses"] += len(g.clauses)
            row["aux_vars"] += g.aux_vars
        return out

    def var_name(self, v: int) -> str:
        obj = self.pool.obj(abs(v))
        if isinstance(obj, tuple) and obj[0] == "x":
            name = f"x[{obj[1]},{obj[2] + 1}]"
        elif isinstance(obj, tuple) and obj[0] == "R":     # own sequential-counter register
            kind, t = obj[1]
            name = f"R{'cap' if kind == 'cap' else 'gen'}{t + 1}[{obj[2]},{obj[3]}]"
        elif isinstance(obj, tuple):
            name = f"aux{abs(v)}"
        else:
            name = f"v{abs(v)}"
        return ("¬" if v < 0 else "") + name

    def clause_str(self, clause: Clause) -> str:
        return "⊥ (klauzolë bosh)" if not clause else "(" + " ∨ ".join(self.var_name(v) for v in clause) + ")"

    def to_dimacs(self) -> str:
        lines = [f"c party seating: {self.instance.n_guests} guests, {self.instance.tables} tables, "
                 f"encoding={self.encoding}, gender={self.gender_mode}",
                 "c x(i,t) variables: " + " ".join(f"{v}=x[{i},{t + 1}]" for (i, t), v in list(self.x.items())[:20])
                 + (" ..." if len(self.x) > 20 else ""),
                 f"p cnf {self.n_vars} {self.n_clauses}"]
        lines += [" ".join(map(str, c)) + " 0" for c in self.clauses()]
        return "\n".join(lines) + "\n"


def encode(inst: SeatingInstance, encoding: str = OWN, gender_mode: str = "bounds") -> Encoding:
    if gender_mode not in ("bounds", "pb"):
        raise ValueError("gender_mode must be 'bounds' or 'pb'")
    pool = IDPool()
    T, C, D = inst.tables, inst.capacity, inst.max_diff
    x = {(g.id, t): pool.id(("x", g.id, t)) for g in inst.guests for t in range(T)}
    enc = Encoding(inst, pool, x, encoding=encoding, gender_mode=gender_mode)

    def add(key: str, kind: str, label: str, build) -> None:
        before = pool.top
        clauses = build()
        enc.groups.append(ClauseGroup(key, kind, label, clauses, pool.top - before))

    for g in inst.guests:
        add(f"guest:{g.id}", "guest", f"{g.label} ulet në saktësisht një tavolinë",
            lambda g=g: exactly_one_pairwise([x[g.id, t] for t in range(T)]))

    for t in range(T):
        add(f"capacity:{t}", "capacity", f"Tavolina {t + 1} ka saktësisht {C} mysafirë",
            lambda t=t: between([x[g.id, t] for g in inst.guests], C, C, pool, ("cap", t), encoding))

    for a, b in sorted(inst.incompatible):
        add(f"incompatible:{a}-{b}", "incompatible",
            f"{inst.guest(a).label} dhe {inst.guest(b).label} jo në të njëjtën tavolinë",
            lambda a=a, b=b: [[-x[a, t], -x[b, t]] for t in range(T)])

    for a, b in sorted(inst.together):
        add(f"together:{a}-{b}", "together",
            f"{inst.guest(a).label} dhe {inst.guest(b).label} në të njëjtën tavolinë",
            lambda a=a, b=b: [c for t in range(T) for c in ([-x[a, t], x[b, t]], [x[a, t], -x[b, t]])])

    men, women = inst.men, inst.women
    for t in range(T):
        if gender_mode == "bounds":
            lo, hi = inst.men_bounds()
            label = f"Tavolina {t + 1}: {lo} ≤ meshkuj ≤ {hi}  (⇔ |M − F| ≤ {D} kur ka {C} mysafirë)"
            build = lambda t=t, lo=lo, hi=hi: between([x[g.id, t] for g in men], lo, hi, pool, ("gen", t), encoding)
        else:
            nf = len(women)
            label = f"Tavolina {t + 1}: {nf} − {D} ≤ Σ_M x + Σ_F ¬x ≤ {nf} + {D}  (⇔ |M − F| ≤ {D})"
            build = lambda t=t, nf=nf: between([x[g.id, t] for g in men] + [-x[g.id, t] for g in women],
                                               nf - D, nf + D, pool, ("gen", t), encoding)
        add(f"gender:{t}", "gender", label, build)
    return enc


def decode(enc: Encoding, model: list[int]) -> dict[int, int]:
    """Model -> seating (guest id -> table). Takes the true x(i,t) literals."""
    true = {v for v in model if v > 0}
    seating: dict[int, int] = {}
    for (gid, t), v in enc.x.items():
        if v in true:
            if gid in seating:
                raise AssertionError(f"guest {gid} assigned twice - encoding bug")
            seating[gid] = t
    return seating
