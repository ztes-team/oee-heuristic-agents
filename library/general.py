# The general units G1-G15 of the companion paper (v10, Section 2.8), once.
# See library/README.md. scripts/sync_general.py copies the helpers each example uses into its
# lib.py, between marker lines, because ZTES gives a specification only the helpers next to it.
#
# Rules: every helper is a pure function of its arguments; no helper reads the record; no helper
# contains an unbounded loop (every loop runs over a fixed finite set, or a fixed number of steps);
# every quantity a criterion compares is an integer, or a rational kept as a pair of integers.


# --- G1 Symmetry of the instance (pattern, certified) ---------------------------------------------

def image_of_literal(perm, lit):
    """The image of a literal under a permutation of the variables 1..n, perm[v - 1] = image of v."""
    v = lit if lit > 0 else -lit
    w = perm[v - 1]
    return w if lit > 0 else -w


def is_permutation(perm):
    """perm lists every variable 1..n exactly once."""
    return sorted(perm) == [v for v in range(1, len(perm) + 1)]


def maps_onto_itself(clauses, perm):
    """G1: the permutation maps the clause set onto itself (clauses compared as sorted lists)."""
    if not is_permutation(perm):
        return False
    original = sorted(sorted(c) for c in clauses)
    image = sorted(sorted(image_of_literal(perm, l) for l in c) for c in clauses)
    return original == image


def swap_perm(nvars, pairs):
    """The permutation of 1..nvars that swaps the variables of each pair [u, v] (pairs disjoint)."""
    perm = [v for v in range(1, nvars + 1)]
    for p in pairs:
        perm[p[0] - 1] = p[1]
        perm[p[1] - 1] = p[0]
    return perm


def image_of_clause(perm, clause):
    """sigma(C), sorted: the orbit clause of C under an admitted symmetry sigma."""
    return sorted(image_of_literal(perm, l) for l in clause)


# --- G2 Symmetry of the problem: rotation and reflection of a tour (pattern, certified) -----------

def canonical(walk, symmetric):
    """The rotation of a closed tour that starts at city 0 and, for a symmetric matrix, the smaller
    of its two directions."""
    k = walk.index(0)
    rot = walk[k:] + walk[:k]
    if not symmetric:
        return rot
    rev = [rot[0]] + [rot[i] for i in range(len(rot) - 1, 0, -1)]
    return rot if rot <= rev else rev


# --- G3 Arc infeasible by windows (anti-pattern, certified) ---------------------------------------

def arc_infeasible(A, B, D, i, j):
    """G3: the earliest service at i plus the travel time exceeds the latest time at j."""
    return A[i] + D[i][j] > B[j]


# --- G4 Precedence (anti-pattern, certified) ------------------------------------------------------

def violates_precedence(pairs, visited, q):
    """G4: visiting q now violates a pair [p, q] whose p is not yet visited."""
    return any(p[1] == q and p[0] not in visited for p in pairs)


def precedence_closure(pairs, N):
    """must[a][b] is True when a must precede b, by the pairs and their transitive closure
    (Warshall, over the N cities)."""
    must = [[False for b in range(N)] for a in range(N)]
    for p in pairs:
        must[p[0]][p[1]] = True
    for k in range(N):
        for a in range(N):
            if must[a][k]:
                for b in range(N):
                    if must[k][b]:
                        must[a][b] = True
    return must


def arc_against_precedence(must, i, j):
    """Arc (i, j) puts i before j; it is excluded when j must precede i."""
    return must[j][i]


# --- G5 Prefix that cannot be repaired (anti-pattern, certified) ----------------------------------

def service_times(A, D, prefix):
    """The start of service at each city of a prefix that leaves city prefix[0] at time 0."""
    t = 0
    out = [0]
    for k in range(1, len(prefix)):
        t = max(t + D[prefix[k - 1]][prefix[k]], A[prefix[k]])
        out.append(t)
    return out


def late_prefix(A, B, D, prefix):
    """G5: the last city of the prefix is reached after its window closes; no extension repairs it."""
    if len(prefix) < 2:
        return False
    return service_times(A, D, prefix)[-1] > B[prefix[-1]]


# --- G6 State reached twice (anti-pattern, certified at the pattern level) ------------------------

def visited_mask(prefix):
    """The visited set of a prefix as an integer bit mask."""
    return sum(1 << c for c in prefix)


def state_key(prefix):
    """The dominance key of a prefix: its visited set and its last city."""
    return [visited_mask(prefix), prefix[-1]]


def dominates(x, y):
    """x = [mask, last, length, time] dominates y on the same key: no longer and no later."""
    return x[0] == y[0] and x[1] == y[1] and x[2] <= y[2] and x[3] <= y[3]


# --- G7 Prefix that cannot beat the incumbent (anti-pattern, certified, contextual) ---------------

def completion_bound(D, prefix, N):
    """A valid lower bound on the length that completes a prefix into a tour back to city 0: every
    city not yet visited, and the depot at the end, is entered by an arc from the last city of the
    prefix or from another city not yet visited."""
    seen = visited_mask(prefix)
    rest = [c for c in range(N) if not (seen >> c) & 1]
    sources = [prefix[-1]] + rest
    total = 0
    for c in rest + [0]:
        total += min(D[s][c] for s in sources if s != c)
    return total if rest else D[prefix[-1]][0]


def cannot_beat(length, bound, incumbent):
    """G7: the prefix length plus a valid completion bound reaches the incumbent."""
    return length + bound >= incumbent


# --- G8 Relaxation with multipliers (pattern, certified; optional) --------------------------------

def goal_reached(U, L):
    """The goal of a gap of at most 0.1 %, in integers: (U - L) * 1000 <= L."""
    return (U - L) * 1000 <= L


# --- G9 Improvable pair of edges (anti-pattern, certified per pair) -------------------------------

def improvable_pair(D, a, b, c, d):
    """G9: the edges {a, c} and {b, d} cannot both be in an optimal tour of a symmetric matrix:
    both reconnections are strictly shorter, d(a,b) + d(c,d) < d(a,c) + d(b,d) and
    d(a,d) + d(b,c) < d(a,c) + d(b,d)."""
    now = D[a][c] + D[b][d]
    return D[a][b] + D[c][d] < now and D[a][d] + D[b][c] < now


def cross3(P, o, a, b):
    """The cross product of the vectors o->a and o->b of integer points P."""
    return (P[a][0] - P[o][0]) * (P[b][1] - P[o][1]) - (P[a][1] - P[o][1]) * (P[b][0] - P[o][0])


def orientation(P, p, q, r):
    """The sign of the turn p -> q -> r: 1 left, -1 right, 0 collinear."""
    v = cross3(P, p, q, r)
    return (v > 0) - (v < 0)


def segments_cross(P, a, c, b, d):
    """The segments a-c and b-d of integer points P cross properly (integer orientation tests).
    Used only to propose candidates for G9; the pair is then checked by improvable_pair."""
    return (orientation(P, a, c, b) * orientation(P, a, c, d) < 0
            and orientation(P, b, d, a) * orientation(P, b, d, c) < 0)


# --- G10 Distances from points in the plane (pattern, empirical) ----------------------------------

def rounded_distance(P, i, j, scale):
    """nint(sqrt(dx^2 + dy^2) / scale) in integers, for integer coordinates scaled by scale."""
    q = (P[i][0] - P[j][0]) ** 2 + (P[i][1] - P[j][1]) ** 2
    r = (isqrt(4 * q) // scale + 1) // 2
    for step in range(3):
        if ((2 * r + 1) * scale) ** 2 <= 4 * q:
            r += 1
    for step in range(3):
        if r > 0 and ((2 * r - 1) * scale) ** 2 > 4 * q:
            r -= 1
    return r


def residual(D, P, scale):
    """G10: [sum of |D[i][j] - rounded distance|, number of pairs], over the pairs i < j."""
    n = len(D)
    total = 0
    for i in range(n):
        for j in range(i + 1, n):
            total += abs(D[i][j] - rounded_distance(P, i, j, scale))
    return [total, n * (n - 1) // 2]


def residual_within(D, P, scale, units):
    """The mean absolute residual is at most `units` distance units."""
    r = residual(D, P, scale)
    return r[0] <= units * r[1]


# --- G11 Order of the convex hull (pattern) ------------------------------------------------------

def hull_order(P):
    """The vertices of the convex hull of integer points P, counterclockwise from the lowest-leftmost
    (Andrew's monotone chain; collinear points on an edge are left out)."""
    idx = [t[2] for t in sorted([[P[k][0], P[k][1], k] for k in range(len(P))])]
    lower = []
    for k in idx:
        for step in range(len(lower)):
            if len(lower) >= 2 and cross3(P, lower[-2], lower[-1], k) <= 0:
                lower.pop()
            else:
                break
        lower.append(k)
    upper = []
    for k in idx[::-1]:
        for step in range(len(upper)):
            if len(upper) >= 2 and cross3(P, upper[-2], upper[-1], k) <= 0:
                upper.pop()
            else:
                break
        upper.append(k)
    return lower[:-1] + upper[:-1]


# --- G12 A failure that repeats (anti-pattern; certified by derivation, empirical by generalization)

def resolve(c1, c2, v):
    """The resolvent of two clauses on variable v (v in c1, -v in c2), or None."""
    if v not in c1 or -v not in c2:
        return None
    out = sorted(set([l for l in c1 if l != v] + [l for l in c2 if l != -v]))
    if any(-l in out for l in out):
        return None
    return out


def anti_unify(diagnoses):
    """The least general generalization of diagnoses of equal length: a position keeps its value if
    every diagnosis agrees on it, and becomes -1 (a variable) otherwise (Plotkin 1970)."""
    if not diagnoses:
        return []
    first = diagnoses[0]
    return [first[k] if all(d[k] == first[k] for d in diagnoses) else -1 for k in range(len(first))]


# --- G13 Arcs shared by good tours (pattern, empirical) -------------------------------------------

def has_arc(walk, i, j):
    """The closed tour uses the directed arc (i, j)."""
    n = len(walk)
    return any(walk[k] == i and walk[(k + 1) % n] == j for k in range(n))


def support(i, j, tours):
    """G13: the number of tours that use the arc (i, j)."""
    return sum(1 for w in tours if has_arc(w, i, j))


def lift(i, j, good, every):
    """The lift of arc (i, j) in the good tours against all recorded tours, as a rational [num, den]."""
    return [support(i, j, good) * len(every), support(i, j, every) * len(good)]


# --- G15 Saturation (control signal, conventional threshold) --------------------------------------

def saturated(new_units, invocations, pending_growth, num, den):
    """G15: fewer than num/den new admitted units per invocation over a window, while Pending grows."""
    return new_units * den < num * invocations and pending_growth > 0
