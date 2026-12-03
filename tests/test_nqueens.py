"""Tests for module 1: Blocked N-Queens with A*."""

import itertools
import math
import random

import pytest

from ai_solver.common import Status
from ai_solver.nqueens import HEURISTICS, Board, astar, find_violations, is_valid_solution
from ai_solver.nqueens.analysis import check_heuristic, exact_cost_to_go
from ai_solver.nqueens.generator import PRESETS, get_preset, random_board
from ai_solver.nqueens.heuristics import has_perfect_matching, h_most_constrained, h_unavailable
from ai_solver.nqueens.model import EMPTY_STATE, queens_to_asp

ALL_H = list(HEURISTICS)
UNSAT = {"unsat3", "unsat4_hidden", "unsat6_hidden", "unsat8_column"}


def brute_force_solvable(board: Board) -> bool:
    """Reference: try every permutation (one queen per row and column)."""
    n = board.n
    for perm in itertools.permutations(range(n)):
        if all(not board.is_blocked(r, c) for r, c in enumerate(perm)) and \
           len({r + c for r, c in enumerate(perm)}) == n and \
           len({r - c for r, c in enumerate(perm)}) == n:
            return True
    return False


# ------------------------------------------------------------------ model
def test_official_asp_example_parses_and_published_solution_is_valid():
    board = Board.from_asp("num(1). num(2). num(3). num(4). block(1,1). block(2,2). block(4,3).")
    assert board.n == 4 and board.blocked == {(0, 0), (1, 1), (3, 2)}
    published = [(1, 0), (3, 1), (0, 2), (2, 3)]   # queen(2,1) queen(4,2) queen(1,3) queen(3,4)
    assert is_valid_solution(board, published)
    assert Board.from_asp(board.to_asp()) == board


def test_checker_detects_each_kind_of_violation():
    board = Board(4, frozenset({(0, 1)}))
    assert any("blocked" in v for v in find_violations(board, [(0, 1), (1, 3), (2, 0), (3, 2)]))
    assert any("attack" in v for v in find_violations(board, [(0, 0), (1, 1), (2, 3), (3, 2)]))
    assert any("expected" in v for v in find_violations(board, [(0, 2)]))


def test_board_rejects_bad_input():
    with pytest.raises(ValueError):
        Board(0)
    with pytest.raises(ValueError):
        Board(4, frozenset({(4, 0)}))


def test_available_mask_matches_naive_attack_test():
    rng = random.Random(0)
    for _ in range(50):
        board = random_board(8, 0.2, rng.randrange(10**6), ensure_solvable=False)
        state = EMPTY_STATE
        for _ in range(rng.randrange(1, 5)):
            options = list(board.successors(state))
            if not options:
                break
            state = rng.choice(options)[1]
        for r in range(state.k, board.n):
            mask = board.available_mask(state, r)
            for c in range(board.n):
                naive = not board.is_blocked(r, c) and all(
                    qc != c and abs(qr - r) != abs(qc - c) for qr, qc in state.queens())
                assert bool(mask >> c & 1) == naive


# ------------------------------------------------------------------ A*
@pytest.mark.parametrize("heuristic", ALL_H)
@pytest.mark.parametrize("preset", [p.key for p in PRESETS])
def test_presets_have_expected_outcome(preset, heuristic):
    board = get_preset(preset).board
    res = astar(board, heuristic)
    if preset in UNSAT:
        assert res.status is Status.INFEASIBLE and res.solution is None
    else:
        assert res.status is Status.FEASIBLE
        assert is_valid_solution(board, res.solution)
        assert res.objective == board.n


@pytest.mark.parametrize("n,expected", [(1, True), (2, False), (3, False), (4, True), (5, True), (8, True), (12, True)])
def test_boards_without_blocks_of_various_sizes(n, expected):
    for key in ("remaining", "matching"):
        res = astar(Board(n), key)
        assert res.status is (Status.FEASIBLE if expected else Status.INFEASIBLE)
        if expected:
            assert is_valid_solution(Board(n), res.solution)


@pytest.mark.parametrize("heuristic", ALL_H)
def test_agrees_with_brute_force_on_random_boards(heuristic):
    """Soundness + completeness: solvable <=> A* finds a valid solution."""
    rng = random.Random(42)
    seen = {True: 0, False: 0}
    for _ in range(80):
        n = rng.randint(4, 7)
        board = random_board(n, rng.choice([0.1, 0.2, 0.3, 0.4]), rng.randrange(10**6), ensure_solvable=False)
        truth = brute_force_solvable(board)
        seen[truth] += 1
        res = astar(board, heuristic)
        assert res.status is (Status.FEASIBLE if truth else Status.INFEASIBLE), board
        if truth:
            assert is_valid_solution(board, res.solution)
    assert seen[True] and seen[False]          # both cases were actually exercised


def test_full_row_blocked_is_proved_infeasible_at_root_by_h3_and_h4():
    board = Board(6, frozenset((2, c) for c in range(6)))
    for key in ("most_constrained", "matching"):
        res = astar(board, key)
        assert res.status is Status.INFEASIBLE and res.stats["expanded"] == 0


def test_blocked_column_only_detected_at_root_by_matching():
    board = get_preset("unsat8_column").board
    assert astar(board, "matching").stats["expanded"] == 0
    assert astar(board, "most_constrained").stats["expanded"] > 0


def test_budget_limit_is_reported_honestly():
    res = astar(Board(12), "most_constrained", max_expansions=5)
    assert res.status is Status.LIMIT_REACHED and res.solution is None
    assert res.stats["expanded"] == 5


@pytest.mark.parametrize("heuristic", ["remaining", "matching"])
def test_expanded_f_values_are_nondecreasing_for_consistent_heuristics(heuristic):
    """With a consistent h, A* expands nodes in nondecreasing f order."""
    res = astar(get_preset("random10").board, heuristic, trace_limit=10_000)
    fs = [s.data["f"] for s in res.trace if s.action in ("expand", "goal")]
    assert fs and all(a <= b for a, b in zip(fs, fs[1:]))


def test_trace_and_statistics_are_consistent():
    res = astar(Board(8), "matching", trace_limit=10_000)
    assert res.trace[0].action == "start" and res.trace[-1].action == "goal"
    assert sum(1 for s in res.trace if s.action == "expand") == res.stats["expanded"]
    assert res.stats["generated"] == sum(len(s.data["children"]) for s in res.trace)
    assert res.stats["pruned"] == sum(1 for s in res.trace for _, h in s.data["children"] if h is None)
    assert res.stats["duplicates"] == 0       # fixed row order => search tree


def test_results_are_reproducible():
    board = random_board(10, 0.2, seed=5)
    a, b = astar(board, "unavailable"), astar(board, "unavailable")
    assert a.solution == b.solution and a.stats == b.stats


# ------------------------------------------------------------------ heuristics
def _check_boards():
    return [Board(6), Board(8), get_preset("asp_example").board, get_preset("unsat6_hidden").board,
            random_board(7, 0.2, 3, ensure_solvable=False), random_board(8, 0.15, 9)]


@pytest.mark.parametrize("key", ["remaining", "matching"])
def test_admissible_heuristics_never_overestimate_and_are_consistent(key):
    for board in _check_boards():
        table = exact_cost_to_go(board)
        chk = check_heuristic(board, key, table)
        assert chk.admissibility_violations == 0
        assert chk.consistency_violations == 0
        assert chk.false_dead_ends == 0


@pytest.mark.parametrize("key", ALL_H)
def test_no_heuristic_prunes_a_completable_state(key):
    """inf may only be returned on proven dead ends (soundness of pruning)."""
    for board in _check_boards():
        assert check_heuristic(board, key).false_dead_ends == 0


def test_h2_h3_counterexample_from_documentation():
    # 4x4, queen in row 1 column 2: completable as (1,3,0,2) -> h* = 3.
    board = Board(4)
    state = board.place(EMPTY_STATE, 1)
    assert exact_cost_to_go(board)[state] == 3
    assert h_unavailable(board, state) == 6 > 3
    assert h_most_constrained(board, state) == 6 > 3


@pytest.mark.parametrize("key", ["unavailable", "most_constrained"])
def test_inadmissible_heuristics_violate_on_8x8(key):
    assert check_heuristic(Board(8), key).admissibility_violations > 0


def test_matching_dominates_remaining_in_dead_end_detection():
    board = Board(8)
    table = exact_cost_to_go(board)
    h4 = check_heuristic(board, "matching", table)
    h1 = check_heuristic(board, "remaining", table)
    assert h1.dead_detected == 0 < h4.dead_detected


def test_perfect_matching_against_brute_force():
    rng = random.Random(1)
    for _ in range(300):
        n = rng.randint(1, 6)
        rows = [rng.randrange(1 << n) for _ in range(rng.randint(1, n))]
        brute = any(all(rows[i] >> p[i] & 1 for i in range(len(rows)))
                    for p in itertools.permutations(range(n), len(rows)))
        assert has_perfect_matching(rows, n) == brute


# ------------------------------------------------------------------ generator
def test_generator_is_reproducible_and_solvable():
    assert random_board(10, 0.25, 3) == random_board(10, 0.25, 3)
    for seed in range(10):
        board = random_board(9, 0.3, seed, ensure_solvable=True)
        assert astar(board, "matching").status is Status.FEASIBLE


def test_queens_to_asp_format():
    assert queens_to_asp([(1, 0), (0, 2)]) == "queen(1,3). queen(2,1)."


def test_infinite_h_at_root_gives_zero_expansions():
    res = astar(Board(5, frozenset((r, 0) for r in range(5))), "matching")
    assert res.status is Status.INFEASIBLE and res.stats["expanded"] == 0
    assert math.isinf(res.trace[0].data["h"])
