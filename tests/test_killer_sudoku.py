"""Tests for module 3: Killer Sudoku as a CSP."""

import pytest

from ai_solver.common import Budget, Status, TraceRecorder
from ai_solver.killer_sudoku import COMPARISON_CONFIGS, Cage, CSPConfig, KillerPuzzle, solve, validate, verify_solution
from ai_solver.killer_sudoku.csp import _Solver
from ai_solver.killer_sudoku.examples import EXAMPLES, get_example
from ai_solver.killer_sudoku.generator import generate, random_cages, random_grid
from ai_solver.killer_sudoku.model import ALL, PEERS, UNITS, bits, is_valid_solution, max_sum, min_sum

BEST = CSPConfig("mrv_degree", "lcv", "propagation")
UNIQUE = [e.key for e in EXAMPLES if e.expected == "unique"]
UNSAT = [e.key for e in EXAMPLES if e.expected == "unsat"]


# ------------------------------------------------------------------ model
def test_geometry():
    assert len(UNITS) == 27 and all(len(u) == 9 for u in UNITS)
    assert all(len(PEERS[i]) == 20 for i in range(81))
    assert KillerPuzzle().count_constraints()["binary_neq"] == 810


def test_digit_sum_bounds():
    assert (min_sum(1), max_sum(1)) == (1, 9)
    assert (min_sum(2), max_sum(2)) == (3, 17)
    assert (min_sum(9), max_sum(9)) == (45, 45)


def test_text_roundtrip_and_parse_errors():
    p = get_example("medium").puzzle
    q = KillerPuzzle.from_text(p.cages_text(), p.givens_text())
    assert sorted(q.cages, key=lambda c: c.anchor) == sorted(p.cages, key=lambda c: c.anchor)
    assert q.givens == p.givens
    with pytest.raises(ValueError):
        KillerPuzzle.from_text("10 R1C1 R1C2")
    with pytest.raises(ValueError):
        KillerPuzzle.from_text("10: R0C1")
    with pytest.raises(ValueError):
        KillerPuzzle.from_text("", "123")


def test_validate_detects_problems():
    overlap = KillerPuzzle([Cage((0, 1), 3), Cage((1, 2), 5)])
    assert any(i.level == "error" for i in validate(overlap))
    assert solve(overlap).status is Status.ERROR
    assert any(i.level == "unsat" for i in validate(KillerPuzzle([Cage((0, 1), 18)])))
    assert any(i.level == "unsat" for i in validate(KillerPuzzle(givens={0: 5, 8: 5})))
    assert any(i.level == "warning" for i in validate(KillerPuzzle([Cage((0, 2), 4)])))      # not connected
    bad_total = KillerPuzzle([Cage(c.cells, c.total + (1 if k == 0 else 0))
                              for k, c in enumerate(get_example("easy").puzzle.cages)])
    assert any("405" in i.message for i in validate(bad_total))


def test_verifier_detects_each_rule():
    e = get_example("easy")
    good = [int(ch) for ch in e.solution]
    assert is_valid_solution(e.puzzle, good)
    swapped = good[:]
    swapped[0], swapped[1] = swapped[1], swapped[0]           # breaks columns and cages
    failed = {rule for rule, ok, _ in verify_solution(e.puzzle, swapped) if not ok}
    assert "Kolonat: 1–9 pa përsëritje" in failed and "Shuma e çdo kafazi" in failed


# ------------------------------------------------------------------ examples
@pytest.mark.parametrize("key", UNIQUE)
def test_unique_examples_have_the_stored_unique_solution(key):
    e = get_example(key)
    res = solve(e.puzzle, BEST, max_solutions=2)
    assert res.status is Status.FEASIBLE and res.details["unique"] is True
    assert "".join(map(str, res.solution)) == e.solution
    assert all(ok for _, ok, _ in res.details["checks"])


@pytest.mark.parametrize("key", UNSAT)
def test_unsolvable_examples_are_proved(key):
    res = solve(get_example(key).puzzle, BEST)
    assert res.status is Status.INFEASIBLE and res.solution is None


def test_hidden_unsat_needs_search_but_is_proved():
    res = solve(get_example("unsat_hidden").puzzle, BEST)
    assert res.status is Status.INFEASIBLE and res.stats["nodes"] > 0
    assert not any(i.level in ("unsat", "error") for i in validate(get_example("unsat_hidden").puzzle))


def test_empty_board_has_multiple_solutions():
    res = solve(KillerPuzzle(), BEST, max_solutions=2)
    assert res.details["unique"] is False and is_valid_solution(KillerPuzzle(), res.solution)


# ------------------------------------------------------------------ techniques
@pytest.mark.parametrize("label", list(COMPARISON_CONFIGS))
def test_every_configuration_finds_the_same_unique_solution(label):
    e = get_example("givens")
    res = solve(e.puzzle, COMPARISON_CONFIGS[label], max_nodes=2_000_000, time_limit_s=60)
    assert res.status is Status.FEASIBLE
    assert "".join(map(str, res.solution)) == e.solution


@pytest.mark.parametrize("label", [k for k, c in COMPARISON_CONFIGS.items() if c.inference != "none"])
def test_inference_configurations_prove_hidden_unsat(label):
    res = solve(get_example("unsat_hidden").puzzle, COMPARISON_CONFIGS[label], max_nodes=2_000_000, time_limit_s=60)
    assert res.status is Status.INFEASIBLE


@pytest.mark.parametrize("label", [k for k, c in COMPARISON_CONFIGS.items() if c.inference == "none"])
def test_basic_backtracking_never_claims_a_solution_on_unsat(label):
    res = solve(get_example("unsat_hidden").puzzle, COMPARISON_CONFIGS[label], max_nodes=20_000, time_limit_s=2)
    assert res.status in (Status.INFEASIBLE, Status.LIMIT_REACHED) and res.solution is None


@pytest.mark.parametrize("inference", ["fc", "propagation"])
def test_inference_is_sound_on_generated_puzzles(inference):
    """Root inference must never remove the value of the (unique) solution."""
    for seed in range(4):
        puzzle, grid = generate(seed)
        s = _Solver(puzzle, CSPConfig("mrv", "ascending", inference), TraceRecorder(0, enabled=False),
                    Budget().start(), 1)
        assert s.initialise()
        assert all(s.dom[i] >> grid[i] & 1 for i in range(81))


def test_forward_checking_cage_bounds():
    # cage {R1C1, R1C2} = 3 must be {1, 2}; after R1C1 = 1, R1C2 must be 2
    p = KillerPuzzle([Cage((0, 1), 3)])
    s = _Solver(p, CSPConfig("static", "ascending", "fc"), TraceRecorder(0, enabled=False), Budget().start(), 1)
    assert s.initialise()
    assert bits(s.dom[0]) == [1, 2] and bits(s.dom[1]) == [1, 2]
    s._set(0, 1 << 1, 1)
    assert s.forward_check(0, 1)
    assert bits(s.dom[1]) == [2]


def test_cage_gac_removes_unsupported_values():
    # 3 cells summing to 7 -> only {1, 2, 4}
    p = KillerPuzzle([Cage((0, 1, 2), 7)])
    s = _Solver(p, BEST, TraceRecorder(0, enabled=False), Budget().start(), 1)
    s.cage_gac(0)
    assert all(bits(s.dom[i]) == [1, 2, 4] for i in (0, 1, 2))


def test_mrv_and_inference_reduce_search_effort():
    p = get_example("givens").puzzle
    basic = solve(p, COMPARISON_CONFIGS["Backtracking bazik"], trace_limit=0)
    best = solve(p, COMPARISON_CONFIGS["MRV + Degree + LCV + Propagim"], trace_limit=0)
    assert best.stats["assignments"] < basic.stats["assignments"]
    assert best.stats["backtracks"] <= basic.stats["backtracks"]


def test_statistics_are_consistent():
    res = solve(get_example("medium").puzzle, COMPARISON_CONFIGS["MRV + LCV + FC"], max_solutions=2)
    st = res.stats
    assert st["variables"] == 81 and st["givens"] == 3
    assert st["backtracks"] <= st["assignments"]
    assert st["eliminations"] > 0


def test_trace_shows_all_step_kinds():
    res = solve(get_example("medium").puzzle, COMPARISON_CONFIGS["MRV + LCV + FC"], trace_limit=100_000)
    kinds = {s.action for s in res.trace}
    assert {"start", "select", "assign", "backtrack", "solution"} <= kinds
    sel = next(s for s in res.trace if s.action == "select")
    assert "cell" in sel.data and sel.data["domain"] and len(sel.data["dom"]) == 81
    assign = next(s for s in res.trace if s.action == "assign" and s.data["removed"])
    assert all(len(x) == 2 for x in assign.data["removed"])


def test_budget_limit_is_honest():
    res = solve(get_example("hard").puzzle, COMPARISON_CONFIGS["Backtracking bazik"], max_nodes=1000, trace_limit=0)
    assert res.status is Status.LIMIT_REACHED and res.solution is None


# ------------------------------------------------------------------ generator
def test_random_grid_is_valid_sudoku_and_cages_are_consistent():
    for seed in range(5):
        g = random_grid(seed)
        assert all({g[i] for i in u} == set(range(1, 10)) for u in UNITS)
        cages = random_cages(g, seed)
        assert sorted(i for c in cages for i in c.cells) == list(range(81))
        assert all(len({g[i] for i in c.cells}) == len(c.cells) for c in cages)
        assert sum(c.total for c in cages) == 405


def test_generator_is_reproducible_and_unique():
    p1, g1 = generate(11)
    p2, g2 = generate(11)
    assert p1.cages_text() == p2.cages_text() and g1 == g2
    res = solve(p1, BEST, max_solutions=2)
    assert res.details["unique"] and res.solution == g1


def test_all_domains_start_full():
    assert bits(ALL) == list(range(1, 10))
