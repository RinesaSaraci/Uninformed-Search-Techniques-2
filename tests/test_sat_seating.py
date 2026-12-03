"""Tests for module 2: party seating as SAT."""

import itertools
import random

import pytest
from pysat.formula import IDPool
from pysat.solvers import Solver

from ai_solver.common import Status
from ai_solver.sat_seating import SeatingInstance, encode, solve_seating, verify_seating
from ai_solver.sat_seating.cardinality import ENCODING_LABELS, OWN, between, exactly_one_pairwise
from ai_solver.sat_seating.diagnostics import diagnose, together_groups
from ai_solver.sat_seating.generator import PRESETS, generate_instance, get_preset, make_guests
from ai_solver.sat_seating.model import Guest

SAT_PRESETS = [p.key for p in PRESETS if p.expected_sat]
FAST_UNSAT = ["unsat_chain", "unsat_eleven", "unsat_men"]
HARD_UNSAT = ["unsat_ratio", "unsat_99"]          # pigeonhole-like counting arguments


# ------------------------------------------------------------------ cardinality encodings
def _check_encoding(n, lo, hi, encoding, signs):
    lits = [s * (i + 1) for i, s in enumerate(signs)]
    pool = IDPool(start_from=n + 1)
    clauses = between(lits, lo, hi, pool, "t", encoding)
    with Solver(name="glucose42", bootstrap_with=[c for c in clauses if c]) as s:
        has_empty = any(not c for c in clauses)
        for assign in itertools.product([0, 1], repeat=n):
            assumptions = [(i + 1) if v else -(i + 1) for i, v in enumerate(assign)]
            total = sum(1 for i, v in enumerate(assign) if (v == 1) == (signs[i] > 0))
            expected = lo <= total <= hi
            got = (not has_empty) and s.solve(assumptions=assumptions)
            assert got == expected, (n, lo, hi, encoding, signs, assign)


@pytest.mark.parametrize("n", range(1, 7))
def test_own_sequential_counter_matches_brute_force(n):
    rng = random.Random(n)
    for lo in range(-1, n + 2):
        for hi in range(-1, n + 2):
            signs = [rng.choice([1, -1]) for _ in range(n)]
            _check_encoding(n, lo, hi, OWN, signs)


@pytest.mark.parametrize("encoding", [e for e in ENCODING_LABELS if e != OWN])
def test_pysat_encodings_match_brute_force(encoding):
    rng = random.Random(0)
    for n in range(1, 6):
        for lo in range(0, n + 1):
            for hi in range(lo, n + 1):
                _check_encoding(n, lo, hi, encoding, [rng.choice([1, -1]) for _ in range(n)])


def test_one_sided_bounds_emit_fewer_clauses():
    lits = list(range(1, 101))
    exact = between(lits, 10, 10, IDPool(start_from=101), "a")
    atmost = between(lits, 0, 10, IDPool(start_from=101), "b")
    assert len(atmost) < 0.6 * len(exact)


def test_exactly_one_pairwise_size():
    assert len(exactly_one_pairwise([1, 2, 3, 4])) == 1 + 6


# ------------------------------------------------------------------ correctness vs brute force
def brute_force(inst: SeatingInstance) -> bool:
    ids = [g.id for g in inst.guests]
    for assign in itertools.product(range(inst.tables), repeat=len(ids)):
        if all(c.ok for c in verify_seating(inst, dict(zip(ids, assign)))):
            return True
    return False


def random_small(rng: random.Random) -> SeatingInstance:
    T, C = rng.choice([(2, 3), (2, 4), (3, 2)])
    G = T * C if rng.random() < 0.85 else T * C - 1
    n_men = rng.randint(0, G)
    inst = SeatingInstance(make_guests(n_men, G - n_men, rng.randrange(10**6)), T, C, rng.randint(0, 2))
    ids = [g.id for g in inst.guests]
    pairs = [tuple(sorted(rng.sample(ids, 2))) for _ in range(rng.randint(0, 4))]
    inst.incompatible = set(pairs[: len(pairs) // 2])
    inst.together = set(pairs[len(pairs) // 2:]) - inst.incompatible
    return inst


@pytest.mark.parametrize("encoding,gender_mode", [(OWN, "bounds"), (OWN, "pb"), ("totalizer", "bounds"),
                                                  ("seqcounter", "pb")])
def test_solver_agrees_with_brute_force(encoding, gender_mode):
    rng = random.Random(hash((encoding, gender_mode)) % 1000)
    seen = {True: 0, False: 0}
    for _ in range(60):
        inst = random_small(rng)
        truth = brute_force(inst)
        seen[truth] += 1
        res = solve_seating(inst, encoding=encoding, gender_mode=gender_mode, time_limit_s=10)
        assert res.status is (Status.FEASIBLE if truth else Status.INFEASIBLE)
        if truth:
            assert all(c.ok for c in verify_seating(inst, res.solution))
        else:
            assert res.solution is None
    assert seen[True] and seen[False]


# ------------------------------------------------------------------ presets (100 guests)
@pytest.mark.parametrize("key", SAT_PRESETS)
def test_sat_presets_produce_verified_seating(key):
    inst = get_preset(key).build()
    res = solve_seating(inst, time_limit_s=30)
    assert res.status is Status.FEASIBLE
    checks = verify_seating(inst, res.solution)
    assert all(c.ok for c in checks) and len(checks) == 5
    assert len(res.solution) == 100
    assert res.stats["primary_vars"] == 1000


@pytest.mark.parametrize("key", FAST_UNSAT)
def test_logical_unsat_presets_are_proved_with_core(key):
    res = solve_seating(get_preset(key).build(), time_limit_s=30)
    assert res.status is Status.INFEASIBLE and res.solution is None
    assert res.details["core"] and res.details["core_minimized"]


def test_contradiction_chain_core_names_the_three_pairs():
    res = solve_seating(get_preset("unsat_chain").build(), time_limit_s=30)
    keys = {c["key"] for c in res.details["core"]}
    assert {"together:1-2", "together:2-3", "incompatible:1-3"} <= keys
    assert len(keys) <= 4                                   # minimal: + one guest's "exactly one table"


@pytest.mark.parametrize("key", HARD_UNSAT)
def test_counting_unsat_is_never_reported_as_sat(key):
    inst = get_preset(key).build()
    res = solve_seating(inst, time_limit_s=1.0)
    assert res.status in (Status.INFEASIBLE, Status.LIMIT_REACHED)
    assert res.solution is None
    assert not all(d.ok for d in diagnose(inst))           # the arithmetic reason is reported


def test_gender_modes_are_equivalent_on_a_full_instance():
    # (UNSAT equivalence is covered by the brute-force tests; the PB form is slow on hard cases.)
    inst = get_preset("mixed").build()
    assert solve_seating(inst, gender_mode="bounds").status is Status.FEASIBLE
    res = solve_seating(inst, gender_mode="pb")
    assert res.status is Status.FEASIBLE and all(c.ok for c in verify_seating(inst, res.solution))


# ------------------------------------------------------------------ model / encoder details
def test_men_bounds():
    g = [Guest(1, "A", "M")]
    assert SeatingInstance(g, 10, 10, 3).men_bounds() == (4, 6)
    assert SeatingInstance(g, 10, 10, 0).men_bounds() == (5, 5)
    lo, hi = SeatingInstance(g, 3, 9, 0).men_bounds()       # odd table, D = 0: impossible
    assert lo > hi


def test_verifier_detects_each_violation():
    inst = SeatingInstance(make_guests(2, 2, 0), tables=2, capacity=2, max_diff=0,
                           incompatible={(1, 2)}, together={(3, 4)})
    lines = verify_seating(inst, {1: 0, 2: 0, 3: 1})        # guest 4 missing, (1,2) together
    bad = {line.constraint[:2] for line in lines if not line.ok}
    assert {"1.", "2.", "3.", "4."} <= bad


def test_instance_validation():
    g = [Guest(1, "A", "M"), Guest(2, "B", "F")]
    with pytest.raises(ValueError):
        SeatingInstance(g, incompatible={(1, 1)})
    with pytest.raises(ValueError):
        SeatingInstance(g, together={(1, 9)})
    with pytest.raises(ValueError):
        SeatingInstance([Guest(1, "A", "M"), Guest(1, "B", "F")])


def test_encoding_sizes_and_dimacs():
    inst = get_preset("free").build()
    enc = encode(inst)
    bd = enc.breakdown()
    assert enc.n_primary == 1000
    assert bd["guest"]["clauses"] == 100 * (1 + 45) and bd["guest"]["aux_vars"] == 0
    header = next(line for line in enc.to_dimacs().splitlines() if line.startswith("p cnf"))
    assert header == f"p cnf {enc.n_vars} {enc.n_clauses}"
    assert enc.clause_str([-enc.x[1, 0], enc.x[2, 3]]) == "(¬x[1,1] ∨ x[2,4])"


def test_generator_reproducible_and_guaranteed_sat():
    a = generate_instance(seed=3)
    b = generate_instance(seed=3)
    assert [g.name for g in a.guests] == [g.name for g in b.guests] and a.together == b.together
    for seed in range(5):
        inst = generate_instance(n_incompatible=120, n_together=40, seed=seed)
        assert solve_seating(inst).status is Status.FEASIBLE
    with pytest.raises(ValueError):
        generate_instance(n_men=80, seed=1)                  # 80 men > 60 allowed


def test_together_groups_union_find():
    inst = SeatingInstance(make_guests(3, 3, 0), together={(1, 2), (2, 3), (5, 6)})
    assert together_groups(inst) == [[1, 2, 3], [5, 6]]
