"""The independent checker of the certificates of the TSP with windows and precedence
(protocol-common, C3).

Written apart from the units: it imports nothing from tsp_units.py or from library/general.py,
and recomputes from the raw model (D, A, B, pairs) everything a certificate relies on. A route
starts at the depot 0 at time 0; at each city the time is the later of arrival and opening, and
the route is late if it passes the closing time; the tour returns to 0.

    Checker(model).check(cert) -> (True, "") or (False, reason)
    check(model, cert), first_invalid(model, certs): the same, for one call

A Checker computes the closure of the pairs and the shortest paths once, with its own code, and
keeps the walk of the last prefix and of every incumbent it has verified; nothing it caches comes
from the run.
"""


def _closure(pairs, n):
    before = [[False] * n for _ in range(n)]
    for p, q in pairs:
        before[p][q] = True
    changed = True
    while changed:                                  # a fixpoint, not Warshall: written apart
        changed = False
        for a in range(n):
            for b in range(n):
                if before[a][b]:
                    for d in range(n):
                        if before[b][d] and not before[a][d]:
                            before[a][d] = True
                            changed = True
    return before


def _shortest_from(D, src):
    """Dijkstra from src over the complete directed graph."""
    n = len(D)
    dist = [None] * n
    dist[src] = 0
    done = [False] * n
    for _ in range(n):
        u, best = -1, None
        for v in range(n):
            if not done[v] and dist[v] is not None and (best is None or dist[v] < best):
                u, best = v, dist[v]
        if u < 0:
            break
        done[u] = True
        for v in range(n):
            if v != u:
                nd = best + D[u][v]
                if dist[v] is None or nd < dist[v]:
                    dist[v] = nd
    return dist


def _walk(model, route):
    """(ok, length, time, why) of a route that starts at the depot."""
    D, A, B = model["D"], model["A"], model["B"]
    if not route or route[0] != 0:
        return False, 0, 0, "does not start at the depot"
    if len(set(route)) != len(route):
        return False, 0, 0, "visits a city twice"
    length, t = 0, 0
    for a, b in zip(route, route[1:]):
        length += D[a][b]
        t = max(t + D[a][b], A[b])
        if t > B[b]:
            return False, length, t, f"late at {b}"
    return True, length, t, ""


def _respects_precedence(model, route):
    pos = {c: i for i, c in enumerate(route)}
    for p, q in model["pairs"]:
        if q in pos and (p not in pos or pos[p] > pos[q]):
            return False
    return True


class Checker:
    def __init__(self, model):
        self.model = model
        self.D, self.A, self.B, self.pairs = model["D"], model["A"], model["B"], model["pairs"]
        self.n = n = len(self.D)
        self.before = _closure(self.pairs, n)
        self.sp = [_shortest_from(self.D, s) for s in range(n)]
        self.global_min = [min(self.D[i][j] for i in range(n) if i != j) for j in range(n)]
        self._last = (None, None)
        self._tours = {}
        self.checked = 0

    def _prefix(self, prefix):
        key = tuple(prefix)
        if self._last[0] != key:
            ok, length, t, why = _walk(self.model, list(prefix))
            if ok and not _respects_precedence(self.model, list(prefix)):
                ok, why = False, "breaks a precedence"
            self._last = (key, (ok, length, t, why))
        return self._last[1]

    def _tour(self, tour, U):
        key = tuple(tour)
        if key not in self._tours:
            D, A, B, n = self.D, self.A, self.B, self.n
            ok, lt, tt, _ = _walk(self.model, list(tour))
            ok = ok and sorted(tour) == list(range(n)) and _respects_precedence(self.model, list(tour))
            if ok:
                lt += D[tour[-1]][0]
                ok = max(tt + D[tour[-1]][0], A[0]) <= B[0]
            self._tours[key] = (ok, lt)
        ok, lt = self._tours[key]
        if not ok:
            return False, "the incumbent is not a feasible tour"
        if lt != U:
            return False, "the incumbent's value is not its length"
        return True, ""

    def check(self, cert):
        self.checked += 1
        D, A, B, n = self.D, self.A, self.B, self.n
        unit, prefix, c, ev = cert["unit"], cert["prefix"], cert["ext"], cert["evidence"]
        ok, length, t, why = self._prefix(prefix)
        if not ok:
            return False, f"the prefix is not a feasible route: {why}"
        if not 0 <= c < n or c in prefix:
            return False, "the extension is not an unvisited city"
        last = prefix[-1]
        l2, t2 = length + D[last][c], max(t + D[last][c], A[c])

        if unit == "G3":
            return (True, "") if A[last] + D[last][c] > B[c] else (False, "the arc is not infeasible by the windows")
        if unit == "G4":
            p, q = ev["pair"]
            if q != c:
                return False, "the pair does not end at the extension"
            if not self.before[p][c]:
                return False, "no precedence requires the pair"
            return (True, "") if p not in prefix else (False, "the required predecessor is already visited")
        if unit == "G5":
            return (True, "") if t2 > B[c] else (False, "the extension is not late")
        if unit == "G5d":
            j, s = ev["city"], ev["bound"]
            if j in prefix or j == c or not 0 <= j < n:
                return False, "the city is not still to be entered"
            if s > self.sp[c][j]:
                return False, "the bound exceeds the shortest path"
            return (True, "") if max(t2 + s, A[j]) > B[j] else (False, "the city can still be reached in time")
        if unit == "G6":
            by = list(ev["by"])
            okb, lb, tb, whyb = _walk(self.model, by)
            if not okb:
                return False, f"the dominating prefix is not feasible: {whyb}"
            if not _respects_precedence(self.model, by):
                return False, "the dominating prefix breaks a precedence"
            if by[-1] != c or set(by) != set(prefix) | {c}:
                return False, "the dominating prefix has another visited set or last city"
            if not (lb <= l2 and tb <= t2 and (lb < l2 or tb < t2)):
                return False, "the kept prefix is not no longer and no later, with one strict"
            return True, ""
        if unit == "G7":
            okt, why = self._tour(ev["U_tour"], ev["U"])
            if not okt:
                return False, why
            seen = set(prefix)
            rest = [j for j in range(n) if j not in seen and j != c]
            js = [j for j, _ in ev["terms"]]
            if len(js) != len(set(js)):
                return False, "a city is counted twice in the bound"
            if set(js) != set(rest) | {0}:
                return False, "the bound does not cover exactly the cities still to enter and the depot"
            pool = [c] + rest
            total = 0
            for j, e in ev["terms"]:
                total += e
                if e <= self.global_min[j]:
                    continue                      # not above the cheapest entry from anywhere
                entries = [D[i][j] for i in pool if i != j
                           and (j == 0 or not self.before[j][i])
                           and not A[i] + D[i][j] > B[j]]
                if entries and e > min(entries):
                    return False, f"the term of city {j} exceeds its cheapest possible entry"
            if l2 + total < ev["U"]:
                return False, "the bound does not reach the incumbent"
            return True, ""
        return False, f"unknown unit {unit}"


def check(model, cert):
    return Checker(model).check(cert)


def first_invalid(model, certs):
    ch = Checker(model)
    for k, cert in enumerate(certs):
        ok, why = ch.check(cert)
        if not ok:
            return {"index": k, "unit": cert["unit"], "prefix": cert["prefix"], "ext": cert["ext"],
                    "premise": cert["evidence"], "reason": why}
    return None
