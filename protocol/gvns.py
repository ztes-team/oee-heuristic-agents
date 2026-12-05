"""The general VNS of Mladenović, Todosijević and Urošević (2013) for the TSP with time windows,
the reference heuristic of tsp-anomaly (design, §4 and open point O4). Not executed by ZTES.

Source: N. Mladenović, R. Todosijević, D. Urošević, An efficient general variable neighborhood
search for large travelling salesman problem with time windows, Yugoslav Journal of Operations
Research 23(1) (2013) 19-30, doi:10.2298/YJOR120530015M. Their first phase is the constructive VNS
of da Silva and Urrutia (Discrete Optimization 7 (2010) 203-211), as described also by Amghar,
Cordeau and Gendron (CIRRELT-2019-29).

Phase 1 (a feasible tour). A random tour is improved by a local search with OR-opt-1 moves and
first improvement on the total lateness, sum over the tour of max(0, start - due date); the moves
are tried in the order: a late customer backward, an on-time customer forward, an on-time customer
backward, a late customer forward. While the tour is late and level < 8, Shake(x, level) makes
`level` random OR-opt-1 moves, the local search follows, and the result replaces x if it is less
late (level back to 1) or level grows by one; a new random tour is drawn when level reaches 8.

Phase 2 (GVNS). VND over, in this order, 1-opt (two adjacent customers exchanged), backward OR-opt-2,
forward OR-opt-2, backward OR-opt-1, forward OR-opt-1 and 2-opt, each a best-improvement local search
over feasible moves; the search goes to the next neighborhood whether or not it improved, and the
whole sequence repeats while any neighborhood improved. Shake(x, k) makes k random feasible OR-opt-1
moves; k runs from 1 to k_max = 30 and returns to 1 when the result of the VND is shorter.

Deviations, all forced by this setting or by what the source leaves open:
1. The stopping rule is the budget B in operations instead of a time limit; an operation is one
   judged move, of either phase or of the shaking, whether or not it is feasible (C1).
2. Precedence pairs (absent in the source): every tour respects them; the random tours of phase 1
   are drawn as random orders that respect them, and a move that would break a pair is judged and
   rejected like an infeasible one.
3. Random choices are counter-based draws (C2): stream "gvns-init" for the random tours,
   "gvns-shake1" and "gvns-shake" for the shaking of the two phases.
4. A random OR-opt-1 move of the shaking is drawn as a customer and a new position, uniformly;
   a drawn move that is infeasible is drawn again, at most 1,000 times for one move, after which
   that move is skipped. The order in which positions are tried in the local search of phase 1
   (nearest position first) is not given by the source.
5. Algorithm 1 of the source is printed as a figure; this implementation follows its description
   in the text. Feasibility of a move is checked with the latest admissible start of every
   position, the role of the array g of the source.
"""
from protocol import rng

K_MAX = 30
MAX_LEVEL = 8
SHAKE_TRIES = 1000
NEIGHBORHOODS = ("1-opt", "or2-backward", "or2-forward", "or1-backward", "or1-forward", "2-opt")


class Budget(Exception):
    pass


class GVNS:
    def __init__(self, model, seed, budget):
        self.D, self.A, self.B, self.N = model.D, model.A, model.B, model.N
        self.pairs = [tuple(p) for p in model.pairs]
        self.preds = {c: [] for c in range(self.N)}
        self.succs = {c: [] for c in range(self.N)}
        for p, q in self.pairs:
            self.preds[q].append(p)
            self.succs[p].append(q)
        self.seed, self.budget = seed, budget
        self.ops = 0
        self.counter = {"gvns-init": 0, "gvns-shake1": 0, "gvns-shake": 0}
        self.best = None                     # (length, tour with the depot first)
        self.curve = []                      # [ops, length] at every new best tour
        self.first_feasible = None
        self.restarts = self.vnd_passes = self.shakes = self.skipped_shakes = 0
        self.moves = {n: 0 for n in NEIGHBORHOODS}

    # --- draws and work ---------------------------------------------------------------------------

    def tick(self, k=1):
        self.ops += k
        if self.ops >= self.budget:
            raise Budget()

    def r(self, stream, index):
        return rng.draw(self.seed, stream, 0, self.counter[stream], index)

    # --- evaluation -------------------------------------------------------------------------------

    def full(self, x):
        """(length, lateness, starts) of the tour 0, x..., 0 with waiting; starts[p] is the start
        of service at position p of t = [0] + x + [0]."""
        D, A, B = self.D, self.A, self.B
        t = [0] + x + [0]
        S = [0] * len(t)
        length = late = 0
        for p in range(1, len(t)):
            a, b = t[p - 1], t[p]
            length += D[a][b]
            S[p] = max(S[p - 1] + D[a][b], A[b])
            if S[p] > B[b]:
                late += S[p] - B[b]
        return length, late, S

    def respects(self, x):
        pos = {c: i for i, c in enumerate(x)}
        return all(pos[p] < pos[q] for p, q in self.pairs if p and q)

    # --- phase 1 ------------------------------------------------------------------------------------

    def random_tour(self):
        k, i = self.counter["gvns-init"], 0
        placed, x = {0}, []
        left = list(range(1, self.N))
        while left:
            ready = [c for c in left if all(p in placed for p in self.preds[c])]
            c = ready[rng.uniform_index(rng.draw(self.seed, "gvns-init", 0, k, i), len(ready))]
            i += 1
            x.append(c)
            placed.add(c)
            left.remove(c)
        self.counter["gvns-init"] += 1
        return x

    def relocate_ok(self, x, i, j):
        """Moving the customer at index i of x to index j keeps every precedence pair."""
        c = x[i]
        if j < i:
            span = set(x[j:i])
            return not any(p in span for p in self.preds[c])
        span = set(x[i + 1:j + 1])
        return not any(q in span for q in self.succs[c])

    @staticmethod
    def relocate(x, i, j):
        y = x[:]
        c = y.pop(i)
        y.insert(j, c)
        return y

    def construct_ls(self, x):
        n = len(x)
        _, late, S = self.full(x)
        while late > 0:
            lates = [i for i in range(n) if S[i + 1] > self.B[x[i]]]
            ontime = [i for i in range(n) if S[i + 1] <= self.B[x[i]]]
            order = ([(i, j) for i in lates for j in range(i - 1, -1, -1)]
                     + [(i, j) for i in ontime for j in range(i + 1, n)]
                     + [(i, j) for i in ontime for j in range(i - 1, -1, -1)]
                     + [(i, j) for i in lates for j in range(i + 1, n)])
            improved = False
            for i, j in order:
                self.tick()
                if not self.relocate_ok(x, i, j):
                    continue
                y = self.relocate(x, i, j)
                _, ly, Sy = self.full(y)
                if ly < late:
                    x, late, S, improved = y, ly, Sy, True
                    break
            if not improved:
                break
        return x, late

    def shake1(self, x, level):
        n, k = len(x), self.counter["gvns-shake1"]
        self.counter["gvns-shake1"] += 1
        idx = 0
        for _ in range(level):
            for _ in range(SHAKE_TRIES):
                self.tick()
                i = rng.uniform_index(rng.draw(self.seed, "gvns-shake1", 0, k, idx), n)
                j = rng.uniform_index(rng.draw(self.seed, "gvns-shake1", 0, k, idx + 1), n)
                idx += 2
                if i != j and self.relocate_ok(x, i, j):
                    x = self.relocate(x, i, j)
                    break
        return x

    def phase1(self):
        while True:
            self.restarts += 1
            x, late = self.construct_ls(self.random_tour())
            level = 1
            while late > 0 and level < MAX_LEVEL:
                y, ly = self.construct_ls(self.shake1(x, level))
                if ly < late:
                    x, late, level = y, ly, 1
                else:
                    level += 1
            if late == 0:
                return x

    # --- phase 2 ------------------------------------------------------------------------------------

    def prepare(self, x):
        """Arrays of the current tour: t, starts S, latest admissible starts L, prefix sums of the
        cost forward (F) and backward (R), and the position of every city."""
        D, B = self.D, self.B
        t = [0] + x + [0]
        m = len(t)
        _, _, S = self.full(x)
        L = [0] * m
        L[m - 1] = B[0]
        for p in range(m - 2, -1, -1):
            L[p] = min(B[t[p]], L[p + 1] - D[t[p]][t[p + 1]])
        F, R = [0] * m, [0] * m
        for p in range(1, m):
            F[p] = F[p - 1] + D[t[p - 1]][t[p]]
            R[p] = R[p - 1] + D[t[p]][t[p - 1]]
        pos = {c: p for p, c in enumerate(t[:-1])}
        return t, S, L, F, R, pos

    def feasible_path(self, t, S, L, start_pos, seq, next_pos):
        """Service from position start_pos (unchanged) along the cities seq, then into the
        unchanged position next_pos: on time at every city of seq and no later than L[next_pos]."""
        D, A, B = self.D, self.A, self.B
        s, a = S[start_pos], t[start_pos]
        for c in seq:
            s = max(s + D[a][c], A[c])
            if s > B[c]:
                return False
            a = c
        s = max(s + D[a][t[next_pos]], A[t[next_pos]])
        return s <= L[next_pos]

    def best_move(self, name, t, S, L, F, R, pos):
        """The best improving feasible move of one neighborhood, as (delta, new tour without
        depot), or None. Every enumerated move costs one operation."""
        D = self.D
        n = len(t) - 2
        best = (0, None)
        if name == "1-opt":
            for p in range(1, n):
                self.tick()
                a, b, c, d = t[p - 1], t[p], t[p + 1], t[p + 2]
                delta = D[a][c] + D[c][b] + D[b][d] - D[a][b] - D[b][c] - D[c][d]
                if delta < best[0] and c not in self.succs[b] \
                        and self.feasible_path(t, S, L, p - 1, (c, b), p + 2):
                    best = (delta, (p, p + 1, "swap"))
        elif name.startswith("or"):
            k = 1 if name.startswith("or1") else 2
            backward = name.endswith("backward")
            for i in range(1, n - k + 2):
                chain = t[i:i + k]
                cin = D[t[i - 1]][chain[0]] + D[chain[-1]][t[i + k]] - D[t[i - 1]][t[i + k]]
                inner = F[i + k - 1] - F[i]
                if backward:
                    targets = range(i - 1, 0, -1)          # insert between t[j-1] and t[j], j < i
                else:
                    targets = range(i + k, n + 1)          # insert between t[j] and t[j+1], j >= i+k
                for j in targets:
                    self.tick()
                    if backward:
                        u, v = t[j - 1], t[j]
                    else:
                        u, v = t[j], t[j + 1]
                    delta = D[u][chain[0]] + inner + D[chain[-1]][v] - D[u][v] - cin - inner
                    if delta >= best[0]:
                        continue
                    if backward:
                        span = t[j:i]
                        if any(p in span for c in chain for p in self.preds[c]):
                            continue
                        ok = self.feasible_path(t, S, L, j - 1, list(chain) + span, i + k)
                    else:
                        span = t[i + k:j + 1]
                        if any(q in span for c in chain for q in self.succs[c]):
                            continue
                        ok = self.feasible_path(t, S, L, i - 1, span + list(chain), j + 1)
                    if ok:
                        best = (delta, (i, j, name))
        else:                                              # 2-opt: reverse t[i..j]
            for i in range(1, n):
                for j in range(i + 1, n + 1):
                    self.tick()
                    delta = (D[t[i - 1]][t[j]] + (R[j] - R[i]) + D[t[i]][t[j + 1]]
                             - D[t[i - 1]][t[i]] - (F[j] - F[i]) - D[t[j]][t[j + 1]])
                    if delta >= best[0]:
                        continue
                    seg = set(t[i:j + 1])
                    if any(p in seg and q in seg for p, q in self.pairs):
                        continue
                    if self.feasible_path(t, S, L, i - 1, t[i:j + 1][::-1], j + 1):
                        best = (delta, (i, j, "2-opt"))
        if best[1] is None:
            return None
        i, j, kind = best[1]
        x = t[1:-1]
        if kind == "swap":
            x[i - 1], x[j - 1] = x[j - 1], x[i - 1]
        elif kind == "2-opt":
            x[i - 1:j] = x[i - 1:j][::-1]
        else:
            k = 1 if kind.startswith("or1") else 2
            chain = x[i - 1:i - 1 + k]
            rest = x[:i - 1] + x[i - 1 + k:]
            at = j - 1 if kind.endswith("backward") else j - k
            x = rest[:at] + chain + rest[at:]
        return best[0], x

    def vnd(self, x):
        improved_any = True
        while improved_any:
            improved_any = False
            self.vnd_passes += 1
            for name in NEIGHBORHOODS:
                while True:
                    arrays = self.prepare(x)
                    mv = self.best_move(name, *arrays)
                    if mv is None:
                        break
                    x = mv[1]
                    self.moves[name] += 1
                    improved_any = True
        return x

    def shake(self, x, k):
        n, d = len(x), self.counter["gvns-shake"]
        self.counter["gvns-shake"] += 1
        self.shakes += 1
        idx = 0
        for _ in range(k):
            t, S, L, _, _, _ = self.prepare(x)
            for _ in range(SHAKE_TRIES):
                self.tick()
                i = rng.uniform_index(rng.draw(self.seed, "gvns-shake", 0, d, idx), n)
                j = rng.uniform_index(rng.draw(self.seed, "gvns-shake", 0, d, idx + 1), n)
                idx += 2
                if i == j or not self.relocate_ok(x, i, j):
                    continue
                y = self.relocate(x, i, j)
                if self.full(y)[1] == 0:
                    x = y
                    break
            else:
                self.skipped_shakes += 1
        return x

    def record(self, x):
        length = self.full(x)[0]
        if self.best is None or length < self.best[0]:
            self.best = (length, [0] + list(x))
            self.curve.append([self.ops, length])

    # --- the run ------------------------------------------------------------------------------------

    def run(self):
        try:
            x = self.phase1()
            self.first_feasible = self.ops
            self.record(x)
            x = self.vnd(x)
            self.record(x)
            fx = self.full(x)[0]
            while True:
                k = 1
                while k <= K_MAX:
                    y = self.vnd(self.shake(x, k))
                    fy = self.full(y)[0]
                    if fy < fx:
                        x, fx, k = y, fy, 1
                        self.record(x)
                    else:
                        k += 1
        except Budget:
            pass
        return self.result()

    def result(self):
        return {"arm": "GVNS", "seed": self.seed, "budget": self.budget, "ops": self.ops,
                "first_feasible": self.first_feasible, "feasible": self.best is not None,
                "best": self.best[0] if self.best else None,
                "best_walk": self.best[1] if self.best else None, "curve": self.curve,
                "restarts": self.restarts, "vnd_passes": self.vnd_passes, "shakes": self.shakes,
                "skipped_shakes": self.skipped_shakes, "moves": self.moves}
