"""Cardinality constraints  lo <= sum(lits) <= hi  translated to CNF.

Own implementation: bidirectional **sequential counter** (after Sinz, 2005).

Registers R(i, j) for i = 1..n, j = 1..K mean "at least j of the first i
literals are true". Clauses force the equivalence in both directions:

    up 1    R(i-1, j)                 -> R(i, j)
    up 2    l_i  and  R(i-1, j-1)     -> R(i, j)
    down 1  R(i, j) -> R(i-1, j)  or  l_i
    down 2  R(i, j) -> R(i-1, j)  or  R(i-1, j-1)

with R(i, 0) = true and R(i, j) = false for j > i (these registers are not
created). By induction on i, every model satisfies R(i, j) <=> (sum of the
first i literals >= j). The bounds are then two unit clauses:

    sum <= hi   :  not R(n, hi + 1)          (only if hi < n)
    sum >= lo   :  R(n, lo)                  (only if lo >= 1)

Only registers up to K = max(lo, hi + 1) are needed: O(n * K) auxiliary
variables. The "up" clauses alone make R(i, j) an over-approximation
(enough for sum <= hi, this is Sinz's encoding); the "down" clauses alone
make it an under-approximation (enough for sum >= lo). Both directions are
emitted only when both bounds are present, so a one-sided bound costs about
2 n K clauses and a two-sided one about 4 n K.

Compared with PySAT's seqcounter on "exactly 10 of 100" (which encodes the
two bounds with two separate counters of 10 registers each): our single
shared counter uses fewer auxiliary variables (1045 vs 1800) but more
clauses (4071 vs 3600).

The module also wraps PySAT's ``CardEnc`` encodings (totalizer, sorting /
cardinality networks, ...) so the UI can compare formula sizes.
"""

from __future__ import annotations

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool

Clause = list[int]

OWN = "seqcounter_own"
PYSAT_ENCODINGS = {
    "seqcounter": EncType.seqcounter,
    "totalizer": EncType.totalizer,
    "sortnetwrk": EncType.sortnetwrk,
    "cardnetwrk": EncType.cardnetwrk,
    "mtotalizer": EncType.mtotalizer,
    "kmtotalizer": EncType.kmtotalizer,
}
ENCODING_LABELS = {
    OWN: "Sequential counter dydrejtimësh (implementim i yni)",
    "seqcounter": "Sequential counter (PySAT)",
    "totalizer": "Totalizer (PySAT)",
    "sortnetwrk": "Sorting network (PySAT)",
    "cardnetwrk": "Cardinality network (PySAT)",
    "mtotalizer": "Modulo totalizer (PySAT)",
    "kmtotalizer": "k-Modulo totalizer (PySAT)",
}


def between(lits: list[int], lo: int, hi: int, pool: IDPool, tag: object,
            encoding: str = OWN) -> list[Clause]:
    """CNF for lo <= sum(lits) <= hi. ``tag`` makes auxiliary names unique."""
    n = len(lits)
    lo, hi = max(lo, 0), min(hi, n)
    if lo > hi:
        return [[]]                       # empty clause: the bound is unsatisfiable
    if lo == 0 and hi == n:
        return []                         # no restriction
    if encoding == OWN:
        return _seq_counter(lits, lo, hi, pool, tag)
    return _pysat(lits, lo, hi, pool, PYSAT_ENCODINGS[encoding])


def _seq_counter(lits: list[int], lo: int, hi: int, pool: IDPool, tag: object) -> list[Clause]:
    n = len(lits)
    K = max(lo, hi + 1 if hi < n else 0)
    up, down = hi < n, lo >= 1          # which direction(s) of the equivalence are needed

    def R(i: int, j: int) -> int:
        return pool.id(("R", tag, i, j))

    clauses: list[Clause] = []
    for i in range(1, n + 1):
        x = lits[i - 1]
        for j in range(1, min(i, K) + 1):
            r = R(i, j)
            prev_j = j <= i - 1                      # does R(i-1, j) exist?
            # up 1 / down 1
            if up:
                if prev_j:
                    clauses.append([-R(i - 1, j), r])
                clauses.append([-x, r] if j == 1 else [-x, -R(i - 1, j - 1), r])   # R(i-1, 0) is true
            if down:
                clauses.append([-r, R(i - 1, j), x] if prev_j else [-r, x])
                if j > 1:
                    clauses.append([-r, R(i - 1, j - 1)] + ([R(i - 1, j)] if prev_j else []))
    if hi < n:
        clauses.append([-R(n, hi + 1)])
    if lo >= 1:
        clauses.append([R(n, lo)])
    return clauses


def _pysat(lits: list[int], lo: int, hi: int, pool: IDPool, enc: int) -> list[Clause]:
    n = len(lits)
    if lo == hi:
        return CardEnc.equals(lits=lits, bound=lo, vpool=pool, encoding=enc).clauses
    out: list[Clause] = []
    if lo > 0:
        out += CardEnc.atleast(lits=lits, bound=lo, vpool=pool, encoding=enc).clauses
    if hi < n:
        out += CardEnc.atmost(lits=lits, bound=hi, vpool=pool, encoding=enc).clauses
    return out


def exactly_one_pairwise(lits: list[int]) -> list[Clause]:
    """At-least-one clause + pairwise at-most-one: no auxiliary variables."""
    clauses = [list(lits)]
    for a in range(len(lits)):
        for b in range(a + 1, len(lits)):
            clauses.append([-lits[a], -lits[b]])
    return clauses
