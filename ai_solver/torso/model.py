"""SpOC-3 "Torso Decompositions" (ESA ACT, GECCO 2024) - problem model.

Specification (official README + evaluation code ``graph_torso_udp``):

* Input: a connected undirected graph G with vertices 0..n-1 (``.gr`` edge list).
* Decision vector: x = [p_1, ..., p_n, t], a permutation of the vertices and a
  threshold t in {0, ..., n-1}.
* Evaluation: scan the permutation; for vertex v let d(v) be the number of its
  current neighbours (neighbours not yet eliminated, including fill edges);
  connect those neighbours pairwise (fill edges) and remove v. d(v) equals the
  out-degree of v in the oriented, filled graph.
* The torso is the last n - t vertices; its width is max{d(p_i) : i >= t}.
  If some d(v) > 500 anywhere in the permutation the width is scored as 501.
* Two objectives, both minimised: [width, t].
* A submission holds up to 20 decision vectors; its quality is the hypervolume
  of their objective points w.r.t. the reference point (n, n); the leaderboard
  score is -HV (lower is better).

Key observation used by the optimisers: one elimination of a permutation gives
d_i for every position i, hence the width for *every* threshold at once,
W(t) = max_{i >= t} d_i (a non-increasing staircase).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

import numpy as np

MAX_TW = 500                      # official sanity bound; worse widths are scored as 501
MAX_VECTORS = 20                  # official limit of decision vectors per submission
PROBLEM_IDS = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}
CHALLENGE_ID = "spoc-3-torso-decompositions"


@dataclass
class Graph:
    n: int
    edges: list[tuple[int, int]]
    name: str = "graph"
    adj: list[int] = field(default_factory=list, repr=False)   # bitset adjacency

    def __post_init__(self) -> None:
        if not self.adj:
            adj = [0] * self.n
            for a, b in self.edges:
                adj[a] |= 1 << b
                adj[b] |= 1 << a
            self.adj = adj

    @property
    def m(self) -> int:
        return len(self.edges)

    def degree(self, v: int) -> int:
        return self.adj[v].bit_count()

    def max_degree(self) -> int:
        return max(a.bit_count() for a in self.adj)

    def is_connected(self) -> bool:
        seen = 1
        frontier = 1
        while frontier:
            nxt = 0
            m = frontier
            while m:
                low = m & -m
                nxt |= self.adj[low.bit_length() - 1]
                m ^= low
            frontier = nxt & ~seen
            seen |= nxt
        return seen.bit_count() == self.n


def parse_gr(text: str, name: str = "graph") -> Graph:
    """Parse the official edge-list format: one ``u v`` pair per line, vertices 0..n-1."""
    edges: set[tuple[int, int]] = set()
    for ln, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith(("#", "c", "p")):
            continue
        parts = line.split()
        if len(parts) != 2 or not all(re.fullmatch(r"\d+", p) for p in parts):
            raise ValueError(f"rreshti {ln}: pritej 'u v' me numra jonegativë, u gjet '{line}'")
        a, b = int(parts[0]), int(parts[1])
        if a == b:
            raise ValueError(f"rreshti {ln}: lak ({a}, {a}) nuk lejohet")
        edges.add((min(a, b), max(a, b)))
    if not edges:
        raise ValueError("skedari nuk përmban asnjë brinjë")
    n = max(max(e) for e in edges) + 1
    return Graph(n, sorted(edges), name)


# ---------------------------------------------------------------- evaluation
@dataclass
class Evaluation:
    degrees: list[int]            # d_i at elimination, per position (truncated if capped)
    capped: bool                  # some d_i > MAX_TW  ->  width scored as 501 for every t
    fill_edges: list[tuple[int, int]] | None = None

    def width(self, t: int) -> int:
        if self.capped:
            return MAX_TW + 1
        return max(self.degrees[t:], default=0)

    def suffix_max(self) -> list[int]:
        """W(t) for t = 0..n-1."""
        out = [0] * len(self.degrees)
        best = 0
        for i in range(len(self.degrees) - 1, -1, -1):
            best = max(best, self.degrees[i])
            out[i] = best
        return out

    def staircase(self) -> list[tuple[int, int]]:
        """Non-dominated (width, t) points obtainable from this permutation."""
        if self.capped:
            return [(MAX_TW + 1, 0)]
        sm = self.suffix_max()
        pts = []
        for t, w in enumerate(sm):
            if t == 0 or w < sm[t - 1]:
                pts.append((w, t))
        return pts


def eliminate(g: Graph, perm: list[int], record_fill: bool = False, cap: int = MAX_TW) -> Evaluation:
    """Elimination game exactly as in the official evaluator (bitset implementation)."""
    adj = list(g.adj)
    degrees: list[int] = []
    fill: list[tuple[int, int]] | None = [] if record_fill else None
    for v in perm:
        nb = adj[v]
        d = nb.bit_count()
        degrees.append(d)
        if d > cap:
            return Evaluation(degrees, True, fill)
        vb = 1 << v
        m = nb
        while m:
            low = m & -m
            u = low.bit_length() - 1
            m ^= low
            if fill is not None:
                new = nb & ~adj[u] & ~low
                while new:
                    lw = new & -new
                    w = lw.bit_length() - 1
                    new ^= lw
                    if u < w:
                        fill.append((u, w))
            adj[u] = (adj[u] | nb) & ~(low | vb)
        adj[v] = 0
    return Evaluation(degrees, False, fill)


def validate_vector(g: Graph, x: list[int]) -> list[str]:
    """Constraint check of one decision vector x = [p_1..p_n, t]."""
    problems = []
    if len(x) != g.n + 1:
        problems.append(f"gjatësia duhet të jetë n + 1 = {g.n + 1}, është {len(x)}")
        return problems
    perm, t = list(x[:-1]), x[-1]
    if sorted(perm) != list(range(g.n)):
        problems.append("pjesa e parë nuk është permutacion i nyjeve 0..n−1")
    if not 0 <= t <= g.n - 1:
        problems.append(f"pragu t = {t} duhet të jetë në {{0, …, {g.n - 1}}}")
    return problems


def fitness(g: Graph, x: list[int]) -> tuple[int, int]:
    """Official objective vector [width, t] of a valid decision vector."""
    probs = validate_vector(g, x)
    if probs:
        raise ValueError("; ".join(probs))
    t = int(x[-1])
    return eliminate(g, list(x[:-1])).width(t), t


# ---------------------------------------------------------------- hypervolume
def nondominated(points: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """2-D minimisation front, sorted by width ascending (t strictly descending)."""
    front: list[tuple[int, int]] = []
    for w, t in sorted(set(points)):
        if not front or t < front[-1][1]:
            front.append((w, t))
    return front


def hypervolume(points: list[tuple[int, int]], ref: tuple[float, float]) -> float:
    """Area dominated by ``points`` (minimisation) and bounded by ``ref``."""
    front = [(w, t) for w, t in nondominated(points) if w < ref[0] and t < ref[1]]
    hv = 0.0
    for k, (w, t) in enumerate(front):
        w_next = front[k + 1][0] if k + 1 < len(front) else ref[0]
        hv += (w_next - w) * (ref[1] - t)
    return hv


def best_subset(points: list[tuple[int, int]], ref: tuple[float, float], k: int = MAX_VECTORS
                ) -> tuple[float, list[tuple[int, int]]]:
    """Exact maximum-hypervolume subset of at most k points (2-D, dynamic programming).

    With the front sorted by width (t descending) and a chosen subset
    j_1 < ... < j_s, HV = sum_r (w_{j_{r+1}} - w_{j_r}) (R_t - t_{j_r}), w_{j_{s+1}} = R_w.
    F_c[j] = best HV using <= c points with the leftmost at j:
        F_1[j] = (R_w - w_j)(R_t - t_j)
        F_c[j] = max(F_{c-1}[j], max_{l > j} (w_l - w_j)(R_t - t_j) + F_{c-1}[l]).
    Vectorised with numpy: O(k m^2) for m front points.
    """
    front = [(w, t) for w, t in nondominated(points) if w < ref[0] and t < ref[1]]
    m = len(front)
    if m == 0:
        return 0.0, []
    if m <= k:
        return hypervolume(front, ref), front
    w = np.array([p[0] for p in front], dtype=float)
    h = ref[1] - np.array([p[1] for p in front], dtype=float)
    F = (ref[0] - w) * h                                       # level c = 1
    gain = (w[None, :] - w[:, None]) * h[:, None]              # gain[j, l]
    mask = np.triu(np.ones((m, m), dtype=bool), 1)
    takes, nexts = [], []                                      # for levels c = 2..k
    for _ in range(k - 1):
        cand = np.where(mask, gain + F[None, :], -np.inf)
        best_l = cand.argmax(axis=1)
        best_v = cand[np.arange(m), best_l]
        take = best_v > F
        takes.append(take)
        nexts.append(best_l)
        F = np.where(take, best_v, F)
    # reconstruct: at level c with leftmost point j, either j continues to nexts (take)
    # or the level-(c-1) solution starting at j is already optimal
    j = int(F.argmax())
    chosen = []
    for c in range(k - 1, 0, -1):          # index c-1 into takes/nexts is level c+1
        if takes[c - 1][j]:
            chosen.append(front[j])
            j = int(nexts[c - 1][j])
    chosen.append(front[j])
    return float(F.max()), chosen


@dataclass
class TorsoSolution:
    """A submission: up to 20 decision vectors with their objective points."""
    vectors: list[list[int]]
    points: list[tuple[int, int]]
    hv: float
    n: int

    @property
    def score(self) -> float:
        """Official leaderboard score (-HV, lower is better)."""
        return -self.hv

    @property
    def hv_ratio(self) -> float:
        return self.hv / (self.n * self.n)


def submission_json(sol: TorsoSolution, problem_id: str) -> str:
    """Official submission format (list with one object)."""
    return json.dumps([{"decisionVector": sol.vectors, "problem": problem_id, "challenge": CHALLENGE_ID}])


def parse_submission(text: str) -> list[list[int]]:
    data = json.loads(text)
    if isinstance(data, list) and data and isinstance(data[0], dict):
        data = data[0].get("decisionVector", [])
    if isinstance(data, dict):
        data = data.get("decisionVector", [])
    if not isinstance(data, list) or not data:
        raise ValueError("nuk u gjet 'decisionVector'")
    if all(isinstance(v, (int, float)) for v in data):
        data = [data]
    return [[int(v) for v in vec] for vec in data]


def evaluate_submission(g: Graph, vectors: list[list[int]]) -> tuple[list[tuple[int, int]], float, list[str]]:
    """Objective points, hypervolume and per-vector problems of a submission."""
    pts, problems = [], []
    if len(vectors) > MAX_VECTORS:
        problems.append(f"lejohen maksimumi {MAX_VECTORS} vektorë, u dhanë {len(vectors)}")
    for k, x in enumerate(vectors[:MAX_VECTORS]):
        p = validate_vector(g, x)
        if p:
            problems.append(f"vektori {k + 1}: " + "; ".join(p))
            continue
        pts.append(fitness(g, x))
    return pts, hypervolume(pts, (g.n, g.n)), problems
