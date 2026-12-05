"""The certified units of the TSP with windows and precedence, as certificates (protocol-common, C3).

Each unit that excludes the extension of a prefix by a city c returns a certificate: the unit, the
prefix, c and the evidence that the independent checker (tsp_checker.py, which shares no code with
this file) needs. Units are evaluated in a fixed order, G3, G4, G5, G5d, G6, G7; in mode "first"
the first that applies is returned, in mode "all" every one that applies (C4, C7).

`faults` injects the errors of the test that must fail (C4); runs never pass it.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = {}
exec((ROOT / "library" / "general.py").read_text(encoding="utf8"), LIB)

ORDER = ("G3", "G4", "G5", "G5d", "G6", "G7")


class Model:
    def __init__(self, D, A, B, pairs):
        self.D, self.A, self.B = D, A, B
        self.pairs = [list(p) for p in pairs]
        self.N = N = len(D)
        self.must = LIB["precedence_closure"](self.pairs, N)
        sp = [row[:] for row in D]
        for k in range(N):
            for i in range(N):
                for j in range(N):
                    if sp[i][k] + sp[k][j] < sp[i][j]:
                        sp[i][j] = sp[i][k] + sp[k][j]
        self.SP = sp
        self.min_in = [min(D[s][c] for s in range(N) if s != c) for c in range(N)]

    def data(self):
        """The raw model, as the checker receives it."""
        return {"D": self.D, "A": self.A, "B": self.B, "pairs": self.pairs}


def extend(model, length, t, last, c):
    """Length and time after appending c to a prefix ending at last."""
    return length + model.D[last][c], max(t + model.D[last][c], model.A[c])


def remember(memo, prefix, length, t):
    """Keep the state of a recorded prefix for G6: (visited set, last city) -> [length, time, prefix]."""
    mask = 0
    for x in prefix:
        mask |= 1 << x
    key = (mask, prefix[-1])
    xs = [x for x in memo.get(key, []) if not (length <= x[0] and t <= x[1])]
    if not any(x[0] <= length and x[1] <= t for x in xs):
        xs.append([length, t, bytes(prefix)])
    memo[key] = xs


def static_terms(model, rest):
    """The default bound of G7: the cheapest entry into every city still to enter, and the depot."""
    return [[j, model.min_in[j]] for j in sorted(rest)] + [[0, model.min_in[0]]]


def certificates(model, prefix, length, t, c, memo=None, incumbent=None, mode="first",
                 terms=None, faults=(), enabled=ORDER):
    """Certificates of the units that exclude prefix + [c].

    incumbent: (U, walk) of a confirmed feasible tour, or None.
    terms: a function (prefix, c, rest) -> [[j, e_j], ...] for G7; static_terms by default.
    enabled: the units in force in the arm; the others are not evaluated.
    """
    D, A, B, N = model.D, model.A, model.B, model.N
    last = prefix[-1]
    visited = set(prefix)
    out = []

    def found(unit, evidence):
        out.append({"unit": unit, "prefix": list(prefix), "ext": c, "evidence": evidence})
        return mode == "first"

    if "G3" in enabled and LIB["arc_infeasible"](A, B, D, last, c):
        if found("G3", {}):
            return out
    for p in (range(N) if "G4" in enabled else ()):
        if model.must[p][c] and p not in visited:
            if found("G4", {"pair": [p, c]}):
                return out
            break
    l2, t2 = extend(model, length, t, last, c)
    if "G5" in enabled and t2 > B[c]:
        if found("G5", {}):
            return out
    rest = [j for j in range(N) if j not in visited and j != c]
    for j in (rest if "G5d" in enabled else ()):
        s = model.SP[c][j] + (50 if "g5d_inflated" in faults else 0)
        if max(t2 + s, A[j]) > B[j]:
            if found("G5d", {"city": j, "bound": s}):
                return out
            break
    if memo is not None and "G6" in enabled:
        mask2 = 0
        for x in prefix:
            mask2 |= 1 << x
        mask2 |= 1 << c
        for x in memo.get((mask2, c), ()):
            if "g6_reversed" in faults:
                dominates = x[0] >= l2 and x[1] >= t2 and (x[0] > l2 or x[1] > t2)
            else:
                dominates = x[0] <= l2 and x[1] <= t2 and (x[0] < l2 or x[1] < t2)
            if dominates:
                if found("G6", {"by": list(x[2])}):
                    return out
                break
    if incumbent is not None and "G7" in enabled:
        U, walk = incumbent
        ts = (terms or (lambda p, cc, r: static_terms(model, r)))(prefix, c, rest)
        if "g7_double" in faults and ts:
            ts = ts + [ts[0]]
        if LIB["cannot_beat"](l2, sum(e for _, e in ts), U):
            found("G7", {"U": U, "U_tour": list(walk), "terms": [list(x) for x in ts]})
    return out
