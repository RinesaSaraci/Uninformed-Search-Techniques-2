"""Reproducible instance generation and preset examples for party seating."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ai_solver.common import make_rng

from .model import Guest, Pair, SeatingInstance, norm_pair

MALE_NAMES = ["Arben", "Besnik", "Dritan", "Erion", "Fatos", "Gëzim", "Ilir", "Jetmir", "Kushtrim", "Labinot",
              "Mentor", "Nderim", "Petrit", "Rinor", "Shpend", "Toni", "Valon", "Ylber", "Agon", "Blerim",
              "Driton", "Endrit", "Florent", "Granit", "Hekuran", "Leart", "Lirim", "Përparim", "Qëndrim", "Visar"]
FEMALE_NAMES = ["Arta", "Blerta", "Drita", "Elira", "Flaka", "Genta", "Hana", "Jeta", "Kaltrina", "Lindita",
                "Mimoza", "Nora", "Pranvera", "Rina", "Shqipe", "Teuta", "Vjosa", "Yllka", "Albana", "Besa",
                "Donika", "Era", "Fjolla", "Gresa", "Iliriana", "Liridona", "Mirjeta", "Rinesa", "Valbona", "Zana"]
INITIALS = "ABDEFGHKLMNPRSTVZ"


def make_guests(n_men: int, n_women: int, seed: int | None) -> list[Guest]:
    """Guests 1..n with Albanian names; gender order is shuffled."""
    rng = make_rng(seed)
    genders = ["M"] * n_men + ["F"] * n_women
    rng.shuffle(genders)
    used: set[str] = set()
    guests = []
    for i, g in enumerate(genders, start=1):
        pool = MALE_NAMES if g == "M" else FEMALE_NAMES
        name = f"{rng.choice(pool)} {rng.choice(INITIALS)}."
        while name in used:
            name = f"{rng.choice(pool)} {rng.choice(INITIALS)}."
        used.add(name)
        guests.append(Guest(i, name, g))  # type: ignore[arg-type]
    return guests


def hidden_seating(inst: SeatingInstance, seed: int | None) -> dict[int, int] | None:
    """A random seating satisfying constraints 1, 2 and 5 (ignoring pairs).

    Returns None when even that is impossible (G != T*C or too many/few men).
    """
    T, C = inst.tables, inst.capacity
    lo, hi = inst.men_bounds()
    men, women = inst.men, inst.women
    if inst.n_guests != T * C or not T * lo <= len(men) <= T * hi:
        return None
    rng = make_rng(seed)
    per_table = [lo] * T
    extra = len(men) - T * lo
    while extra:
        t = rng.randrange(T)
        if per_table[t] < hi:
            per_table[t] += 1
            extra -= 1
    m, w = [g.id for g in men], [g.id for g in women]
    rng.shuffle(m)
    rng.shuffle(w)
    seating: dict[int, int] = {}
    for t in range(T):
        for _ in range(per_table[t]):
            seating[m.pop()] = t
        for _ in range(C - per_table[t]):
            seating[w.pop()] = t
    return seating


def generate_instance(
    n_guests: int = 100, tables: int = 10, capacity: int = 10, max_diff: int = 3,
    n_men: int | None = None, n_incompatible: int = 40, n_together: int = 20,
    seed: int | None = 0, guarantee_sat: bool = True,
) -> SeatingInstance:
    """Random instance. With ``guarantee_sat`` the pairs are sampled from a
    hidden valid seating (together = same table, incompatible = different
    tables), so a solution is known to exist. Otherwise pairs are uniform."""
    rng = make_rng(seed)
    n_men = n_guests // 2 if n_men is None else n_men
    inst = SeatingInstance(make_guests(n_men, n_guests - n_men, rng.randrange(2**31)),
                           tables, capacity, max_diff)
    ids = [g.id for g in inst.guests]
    hidden = hidden_seating(inst, rng.randrange(2**31)) if guarantee_sat else None
    if guarantee_sat and hidden is None:
        raise ValueError("cannot guarantee SAT: guests != tables*capacity or gender counts out of range")

    def sample(k: int, accept: Callable[[int, int], bool], taken: set[Pair]) -> set[Pair]:
        out: set[Pair] = set()
        attempts = 0
        while len(out) < k and attempts < 200 * (k + 1):
            attempts += 1
            a, b = rng.sample(ids, 2)
            p = norm_pair(a, b)
            if p not in taken and p not in out and accept(a, b):
                out.add(p)
        return out

    same = (lambda a, b: hidden[a] == hidden[b]) if hidden else (lambda a, b: True)
    diff = (lambda a, b: hidden[a] != hidden[b]) if hidden else (lambda a, b: True)
    inst.together = sample(n_together, same, set())
    inst.incompatible = sample(n_incompatible, diff, inst.together)
    return inst


def _chain(ids: list[int]) -> set[Pair]:
    return {norm_pair(a, b) for a, b in zip(ids, ids[1:])}


@dataclass(frozen=True)
class Preset:
    key: str
    label: str
    note: str
    expected_sat: bool
    build: Callable[[], SeatingInstance]


def _base(**kw) -> SeatingInstance:
    args = dict(n_incompatible=0, n_together=0, seed=1)
    args.update(kw)
    return generate_instance(**args)


def _contradiction_chain() -> SeatingInstance:
    inst = _base(n_incompatible=30, n_together=10, seed=5)
    inst.together |= {(1, 2), (2, 3)}
    inst.incompatible = (inst.incompatible - {(1, 3)} - inst.together) | {(1, 3)}
    inst.together -= {(1, 3)}
    return inst


def _group_of_eleven() -> SeatingInstance:
    inst = _base(seed=6)
    inst.together = _chain(list(range(1, 12)))
    return inst


def _seven_men_together() -> SeatingInstance:
    inst = _base(seed=7)
    inst.together = _chain([g.id for g in inst.men[:7]])
    return inst


def _too_many_men() -> SeatingInstance:
    return generate_instance(n_men=70, n_incompatible=0, n_together=0, seed=8, guarantee_sat=False)


def _ninety_nine_guests() -> SeatingInstance:
    inst = _base(seed=9)
    inst.guests = inst.guests[:-1]
    return inst


PRESETS: tuple[Preset, ...] = (
    Preset("free", "Pa çifte të kufizuara", "100 mysafirë (50 M / 50 F), vetëm kufizimet 1, 2 dhe 5.",
           True, lambda: _base(seed=1)),
    Preset("incompatible", "Me çifte të papajtueshme", "80 çifte që nuk mund të ulen bashkë.",
           True, lambda: _base(n_incompatible=80, seed=2)),
    Preset("together", "Me çifte që rrinë bashkë", "40 çifte që duhet të ulen në të njëjtën tavolinë.",
           True, lambda: _base(n_together=40, seed=3)),
    Preset("gender_tight", "Kufizim gjinor i ngushtë (60 M / 40 F)",
           "Me 60 meshkuj, çdo tavolinë duhet të ketë saktësisht 6 M dhe 4 F (|6 − 4| = 2 ≤ 3; "
           "7 M do jepte |7 − 3| = 4 > 3).", True,
           lambda: generate_instance(n_men=60, n_incompatible=30, n_together=15, seed=4)),
    Preset("mixed", "Kombinim i plotë", "50 të papajtueshëm + 25 bashkë + balancë gjinore, SAT i garantuar.",
           True, lambda: generate_instance(n_incompatible=50, n_together=25, seed=10)),
    Preset("unsat_chain", "UNSAT: zinxhir kontradiktor",
           "#1 bashkë me #2, #2 bashkë me #3, por #1 dhe #3 të papajtueshëm.", False, _contradiction_chain),
    Preset("unsat_eleven", "UNSAT: 11 mysafirë duhet bashkë",
           "Zinxhir 'bashkë' #1–#2–…–#11: kërkon 11 vende në një tavolinë me 10 karrige.", False, _group_of_eleven),
    Preset("unsat_men", "UNSAT: 7 meshkuj duhet bashkë",
           "7 meshkuj në të njëjtën tavolinë japin të paktën |7 − 3| = 4 > 3.", False, _seven_men_together),
    Preset("unsat_ratio", "UNSAT: 70 meshkuj / 30 femra",
           "Çdo tavolinë lejon maksimumi 6 meshkuj → maksimumi 60 meshkuj gjithsej.", False, _too_many_men),
    Preset("unsat_99", "UNSAT: 99 mysafirë",
           "10 tavolina × 10 karrige kërkojnë saktësisht 100 mysafirë.", False, _ninety_nine_guests),
)


def get_preset(key: str) -> Preset:
    for p in PRESETS:
        if p.key == key:
            return p
    raise KeyError(key)
