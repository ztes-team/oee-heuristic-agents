"""City contributions of tsp-coop (design, §2): the cheapest still possible entry into a city.

For a continuation, a prefix extended by a candidate c, R is the set of cities still unvisited
after c. City j in R or the depot 0 contributes the minimum of D[i][j] over i in ({c} | R) - {j},
excluding an arc i -> j when j must precede i (transitive closure of the pairs) or when it is
infeasible by the windows alone (G3: A[i] + D[i][j] > B[j]). The key of a contribution is
(model, c, R, j); it carries no time, which is why only the static test of G3 is used.

A report is the whole message of one city: its contributions for every open candidate whose
continuation it can enter. The unit of an intervention is a whole report (design, §4).
"""


def rest_after(model, prefix, c):
    seen = set(prefix) | {c}
    return [j for j in range(model.N) if j not in seen]


def contribution(model, prefix, c, j):
    """e_j for the continuation prefix + [c], or None if no predecessor is possible."""
    R = rest_after(model, prefix, c)
    if j != 0 and j not in R:
        raise ValueError("the city is not still to be entered")
    pool = [c] + R
    values = [model.D[i][j] for i in pool if i != j
              and (j == 0 or not model.must[j][i])
              and not model.A[i] + model.D[i][j] > model.B[j]]
    return min(values) if values else None


def report(model, prefix, candidates, j):
    """The report of city j: {candidate: e_j} for every open candidate whose continuation j enters."""
    out = {}
    for c in candidates:
        if c == j:
            continue
        if j == 0 or j in rest_after(model, prefix, c):
            e = contribution(model, prefix, c, j)
            if e is not None:
                out[c] = e
    return out


def terms(model, prefix, c, reports):
    """The terms of the bound of G7 for prefix + [c]: the static default of every city still to
    enter and of the depot, each replaced by the value of a visible report where there is one."""
    R = rest_after(model, prefix, c)
    ts = {j: model.min_in[j] for j in R + [0]}
    for rep in reports:
        for (cand, j), e in rep.items():
            if cand == c and j in ts:
                ts[j] = e
    return [[j, ts[j]] for j in sorted(R)] + [[0, ts[0]]]


def as_keys(j, rep):
    """A report of city j as {(candidate, j): value}, the form `terms` reads."""
    return {(c, j): e for c, e in rep.items()}
