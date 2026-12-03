"""Initial solutions (permutations) for the torso problem.

* ``random``      uniform random permutation (like the official ``udp.example()``);
                  on medium/hard it almost always exceeds width 500 (scored 501).
* ``min_degree``  greedy elimination: repeatedly eliminate a vertex of minimum
                  current degree (classic treewidth heuristic). Small degrees at
                  elimination give a small width for large torsos.
* ``min_degree_random``  the same with random tie-breaking among the vertices of
                  minimum degree (diverse starting points, used by the GA).
"""

from __future__ import annotations

import heapq
import random

from .model import Graph

CONSTRUCTIONS = {
    "min_degree": "Min-degree (lakmitare)",
    "min_degree_random": "Min-degree me barazime të rastit",
    "random": "Permutacion i rastit",
}


def min_degree_order(g: Graph, rng: random.Random | None = None) -> list[int]:
    adj = list(g.adj)
    alive = [True] * g.n
    tie = (lambda: rng.random()) if rng else (lambda: 0.0)
    heap = [(a.bit_count(), tie(), v) for v, a in enumerate(adj)]
    heapq.heapify(heap)
    order: list[int] = []
    while heap:
        d, _, v = heapq.heappop(heap)
        if not alive[v] or adj[v].bit_count() != d:
            continue
        alive[v] = False
        order.append(v)
        nb = adj[v]
        m = nb
        while m:
            low = m & -m
            u = low.bit_length() - 1
            m ^= low
            adj[u] = (adj[u] | nb) & ~(low | (1 << v))
            heapq.heappush(heap, (adj[u].bit_count(), tie(), u))
        adj[v] = 0
    return order


def initial_permutation(g: Graph, method: str, rng: random.Random) -> list[int]:
    if method == "random":
        p = list(range(g.n))
        rng.shuffle(p)
        return p
    if method == "min_degree":
        return min_degree_order(g)
    if method == "min_degree_random":
        return min_degree_order(g, rng)
    raise ValueError(f"unknown construction '{method}'")
