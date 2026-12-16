"""A refutation of PHP(n+1, n) in resolution with the global rule of symmetry, written and checked
step by step (Proposition 4.8(b) of the companion paper). Not executed by ZTES.

The clause set of Proposition 4.8 comprises the pigeon clauses p(i,1) | ... | p(i,n), i = 1..n+1, and the hole
clauses -p(i,j) | -p(k,j), i < k. The global rule: from a clause C derived from F and a permutation s
of the variables that maps F onto itself, infer s(C) (Krishnamurthy 1985).

R_m is the clause OR_{i<=m} OR_{j>=m} p(i,j). R_1 is the first pigeon clause, R_{n+1} is empty. From
R_m, the transpositions of pigeons k and m+1 (k <= m) give m symmetric images; with the hole clauses
of hole m they give R_{m+1} in m(m+1) resolution steps. Every symmetry step is checked to map F onto
itself, every resolution step to resolve on the named literal without a tautology, and every clause to
be derived from F. In all, n(n+1)(n+2)/3 resolution steps and n(n+1)/2 symmetry steps.

    python examples/ksat-sym/php_res_sym.py 10
"""
import sys
from itertools import combinations


def php(n):
    """The clauses of PHP(n+1, n); a literal is (sign, pigeon, hole)."""
    pigeons = {frozenset((+1, i, j) for j in range(1, n + 1)) for i in range(1, n + 2)}
    holes = {frozenset({(-1, i, j), (-1, k, j)})
             for j in range(1, n + 1) for i, k in combinations(range(1, n + 2), 2)}
    return pigeons | holes


def image(swap, clause):
    """The image of a clause under a permutation of the pigeons, given as a dict."""
    return frozenset((s, swap.get(i, i), j) for s, i, j in clause)


def maps_onto_itself(F, swap):
    return {image(swap, c) for c in F} == F


def resolve(c1, c2, pivot):
    """Resolve c1, which contains the positive literal pivot, with c2, which contains its negation."""
    negation = (-pivot[0], pivot[1], pivot[2])
    assert pivot in c1 and negation in c2, "not a resolution step"
    r = (c1 - {pivot}) | (c2 - {negation})
    assert not any((-s, i, j) in r for s, i, j in r), "tautology"
    return r


def refute(n):
    """Write the refutation and check every step; return the counts."""
    F = php(n)
    derived = set(F)
    steps = {"resolution": 0, "symmetry": 0}
    Rm = frozenset((+1, 1, j) for j in range(1, n + 1))
    assert Rm in F
    for m in range(1, n + 1):
        R = frozenset((+1, l, j) for l in range(1, m + 2) for j in range(m + 1, n + 1))
        A = {m + 1: Rm}
        for k in range(1, m + 1):
            swap = {k: m + 1, m + 1: k}
            assert Rm in derived and maps_onto_itself(F, swap)
            A[k] = image(swap, Rm)
            derived.add(A[k])
            steps["symmetry"] += 1
        for k, clause in A.items():
            assert clause <= frozenset((+1, l, m) for l in range(1, m + 2) if l != k) | R
        B = {}
        for k in range(2, m + 2):
            cur = A[k]
            for l in range(1, m + 2):
                if l != k and (+1, l, m) in cur:
                    hole = frozenset({(-1, k, m), (-1, l, m)})
                    assert hole in F
                    cur = resolve(cur, hole, (+1, l, m))
                    derived.add(cur)
                    steps["resolution"] += 1
            assert cur <= R | {(-1, k, m)}
            B[k] = cur
        cur = A[1]
        for l in range(2, m + 2):
            if (+1, l, m) in cur:
                if (-1, l, m) in B[l]:
                    cur = resolve(cur, B[l], (+1, l, m))
                    steps["resolution"] += 1
                else:
                    cur = B[l]
                derived.add(cur)
        assert cur <= R
        Rm = cur
    assert Rm == frozenset(), "the last clause is not empty"
    return steps


if __name__ == "__main__":
    top = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    for n in range(1, top + 1):
        s = refute(n)
        print(f"n = {n}: {len(php(n))} clauses, {s['resolution']} resolution steps, "
              f"{s['symmetry']} symmetry steps")
