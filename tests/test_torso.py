"""Tests for module 4: SpOC-3 Torso Decompositions with metaheuristics."""

import itertools
import json
import random

import pytest

from ai_solver.common import Status
from ai_solver.torso import ALGORITHMS, optimize
from ai_solver.torso.construct import initial_permutation, min_degree_order
from ai_solver.torso.experiments import convergence, run_comparison, summarize
from ai_solver.torso.instances import README_EXAMPLE_VECTOR, load_instance
from ai_solver.torso.metaheuristics import order_crossover, random_move
from ai_solver.torso.model import (
    MAX_TW, Graph, TorsoSolution, best_subset, eliminate, evaluate_submission, fitness, hypervolume,
    nondominated, parse_gr, parse_submission, submission_json, validate_vector,
)


def official_perm2fitness(n, edges, perm, t, max_tw=MAX_TW):
    """Literal port of graph_torso_udp._perm2fitness (official evaluator), with sets instead of torch."""
    nb = {v: set() for v in range(n)}
    for a, b in edges:
        nb[a].add(b)
        nb[b].add(a)
    max_degree = 0
    for step, vertex in enumerate(perm):
        nz = set(nb[vertex])
        degree = len(nz)
        if step >= t and degree > max_degree:
            max_degree = degree
        if degree > max_tw:
            max_degree = max_tw + 1
            break
        for a in nz:
            for b in nz:
                if a != b:
                    nb[a].add(b)
        for u in nz:
            nb[u].discard(vertex)
        nb[vertex] = set()
    return max_degree


def random_graph(n, p, seed):
    rng = random.Random(seed)
    edges = [(i, i + 1) for i in range(n - 1)]                    # path -> connected
    edges += [(a, b) for a in range(n) for b in range(a + 2, n) if rng.random() < p]
    return Graph(n, edges, f"rand{seed}")


# ------------------------------------------------------------------ official semantics
def test_readme_example_matches_official_description():
    g = load_instance("readme")
    assert g.n == 10 and g.m == 9
    assert fitness(g, README_EXAMPLE_VECTOR) == (2, 6)           # torso size 4, width 2 (README)


@pytest.mark.parametrize("seed", range(6))
def test_bitset_evaluation_equals_official_algorithm(seed):
    g = random_graph(25, 0.15, seed)
    rng = random.Random(seed)
    for _ in range(10):
        perm = list(range(g.n))
        rng.shuffle(perm)
        ev = eliminate(g, perm)
        for t in range(g.n):
            assert ev.width(t) == official_perm2fitness(g.n, g.edges, perm, t)


def test_cap_semantics_match_official():
    g = random_graph(30, 0.5, 1)
    perm = list(range(g.n))
    for t in (0, 5, 29):
        ev = eliminate(g, perm, cap=4)
        expected = official_perm2fitness(g.n, g.edges, perm, t, max_tw=4)
        got = 5 if ev.capped else ev.width(t)                   # capped widths are scored max_tw + 1
        assert got == expected


def test_bitset_evaluation_on_official_easy_instance():
    g = load_instance("easy")
    perm = min_degree_order(g)
    ev = eliminate(g, perm)
    for t in (0, 500, 1300, 1356):
        assert ev.width(t) == official_perm2fitness(g.n, g.edges, perm, t)


def test_staircase_is_exact_trade_off_of_a_permutation():
    g = random_graph(30, 0.2, 7)
    ev = eliminate(g, list(range(g.n)))
    widths = [ev.width(t) for t in range(g.n)]
    assert ev.suffix_max() == widths
    assert nondominated([(w, t) for t, w in enumerate(widths)]) == sorted(ev.staircase())


def test_fill_edges_recorded():
    g = load_instance("readme")
    ev = eliminate(g, README_EXAMPLE_VECTOR[:-1], record_fill=True)
    assert ev.fill_edges and all(u < w for u, w in ev.fill_edges)


# ------------------------------------------------------------------ input / output
def test_official_instances_load():
    for key, n, m in (("easy", 1357, 2280), ("medium", 1399, 13799), ("hard", 2426, 253895)):
        g = load_instance(key)
        assert (g.n, g.m) == (n, m) and g.is_connected()


def test_parse_gr_errors():
    with pytest.raises(ValueError):
        parse_gr("0 1\n1")
    with pytest.raises(ValueError):
        parse_gr("2 2")
    with pytest.raises(ValueError):
        parse_gr("")


def test_vector_validation():
    g = load_instance("readme")
    assert validate_vector(g, README_EXAMPLE_VECTOR) == []
    assert validate_vector(g, README_EXAMPLE_VECTOR[:-1])                       # wrong length
    assert validate_vector(g, [0] * 10 + [3])                                  # not a permutation
    assert validate_vector(g, list(range(10)) + [10])                          # t out of range
    with pytest.raises(ValueError):
        fitness(g, [0] * 11)


def test_submission_roundtrip_and_evaluation():
    g = load_instance("readme")
    vecs = [README_EXAMPLE_VECTOR, list(range(10)) + [0]]
    pts = [fitness(g, v) for v in vecs]
    sol = TorsoSolution(vecs, pts, hypervolume(pts, (10, 10)), 10)
    text = submission_json(sol, "small-graph")
    data = json.loads(text)
    assert data[0]["challenge"] == "spoc-3-torso-decompositions" and data[0]["problem"] == "small-graph"
    assert parse_submission(text) == vecs
    pts2, hv, probs = evaluate_submission(g, parse_submission(text))
    assert not probs and pts2 == pts and hv == sol.hv
    _, _, probs = evaluate_submission(g, [[0] * 11] * 21)
    assert any("20" in p for p in probs)


# ------------------------------------------------------------------ hypervolume
def test_hypervolume_known_values():
    assert hypervolume([(2, 6)], (10, 10)) == 8 * 4
    assert hypervolume([(2, 6), (5, 1)], (10, 10)) == 3 * 4 + 5 * 9
    assert hypervolume([(2, 6), (3, 7)], (10, 10)) == 32                     # dominated point ignored
    assert hypervolume([(10, 0)], (10, 10)) == 0


def test_best_subset_is_exact():
    rng = random.Random(3)
    for _ in range(40):
        pts = [(rng.randrange(30), rng.randrange(30)) for _ in range(rng.randint(1, 12))]
        k = rng.randint(1, 5)
        brute = max(hypervolume(list(c), (30, 30)) for r in range(1, k + 1)
                    for c in itertools.combinations(nondominated(pts), r))
        hv, chosen = best_subset(pts, (30, 30), k)
        assert abs(hv - brute) < 1e-9
        assert len(chosen) <= k and abs(hypervolume(chosen, (30, 30)) - hv) < 1e-9


# ------------------------------------------------------------------ operators
def test_neighbourhood_operators_keep_permutations():
    g = random_graph(40, 0.1, 2)
    perm = list(range(g.n))
    ev = eliminate(g, perm)
    rng = random.Random(0)
    for op in ("swap", "insert", "reverse", "guided"):
        for _ in range(50):
            p, moved, name = random_move(perm, ev, rng, {op: 1.0}, 10)
            assert sorted(p) == perm and name == op and p != perm and moved
    for _ in range(50):
        a, b = perm[:], perm[:]
        rng.shuffle(b)
        assert sorted(order_crossover(a, b, rng)) == perm


def test_initial_permutations_are_valid():
    g = load_instance("easy")
    for m in ("random", "min_degree", "min_degree_random"):
        assert sorted(initial_permutation(g, m, random.Random(1))) == list(range(g.n))


# ------------------------------------------------------------------ metaheuristics
@pytest.mark.parametrize("algorithm", list(ALGORITHMS))
def test_algorithms_return_valid_submissions(algorithm):
    g = load_instance("easy")
    res = optimize(g, algorithm, seed=3, max_evals=60, init_method="min_degree")
    sol = res.solution
    assert res.status is Status.FEASIBLE                                    # never "optimal"
    assert 1 <= len(sol.vectors) <= 20 and res.stats["evaluations"] == 60
    pts, hv, probs = evaluate_submission(g, sol.vectors)
    assert not probs and sorted(pts) == sorted(sol.points) and abs(hv - sol.hv) < 1e-6
    assert sol.hv >= res.details["f_init"] * g.n * g.n - 1e-6               # never worse than the start
    assert res.details["history"] and res.details["history"][-1]["evaluations"] == 60


@pytest.mark.parametrize("algorithm", list(ALGORITHMS))
def test_algorithms_improve_a_random_start(algorithm):
    g = load_instance("easy")
    res = optimize(g, algorithm, seed=1, max_evals=150, init_method="random")
    assert res.solution.hv > res.details["f_init"] * g.n * g.n


def test_runs_are_reproducible_with_a_seed():
    g = load_instance("easy")
    a = optimize(g, "simulated_annealing", seed=5, max_evals=80)
    b = optimize(g, "simulated_annealing", seed=5, max_evals=80)
    assert a.solution.vectors == b.solution.vectors and a.solution.hv == b.solution.hv


def test_tie_break_never_reorders_different_hypervolumes():
    g = load_instance("easy")
    from ai_solver.torso.metaheuristics import Context
    ctx_t = Context(g, random.Random(0), None, None, tie_break=True)
    ctx_p = Context(g, random.Random(0), None, None, tie_break=False)
    rng = random.Random(1)
    perms = [min_degree_order(g, rng) for _ in range(6)]
    vals = [(ctx_t.evaluate(p)[0], ctx_p.evaluate(p)[0]) for p in perms]
    for (t1, p1), (t2, p2) in itertools.combinations(vals, 2):
        if p1 != p2:
            assert (t1 > t2) == (p1 > p2)


def test_time_limit_stops_the_search():
    g = load_instance("easy")
    res = optimize(g, "hill_climbing", max_evals=None, time_limit_s=0.5)
    assert res.elapsed_s < 3 and res.details["stop_reason"] == "kufiri kohor"


def test_experiment_helpers():
    g = load_instance("readme")
    rows = run_comparison(g, seeds=[1, 2], max_evals=30)
    summary = summarize(rows)
    assert {s["algorithm"] for s in summary} == set(ALGORITHMS) and all(s["runs"] == 2 for s in summary)
    conv = convergence(rows, points=10)
    assert all(len(v[0]) == 10 for v in conv.values())
