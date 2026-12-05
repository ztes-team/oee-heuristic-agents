"""The native engine of tsp-coop (design, §2–§5).

Three constructors take turns, one decision each, on one shared record: the incumbent, the memory
of G6 and the city contributions. A decision opens with the candidates that G3, G4, G5, G5d and G6
leave; G7 then excludes those whose bound, the static defaults replaced by the contributions
admitted so far, reaches the incumbent. Two city checks follow, chosen by the arm's order (RR or
PR); each computes its city's contributions for the open candidates that lack them. The candidates
are judged again and one is drawn (C2), or the attempt ends.

The unit of intervention is a report, all the contributions of one city (design, §4). For every
decision with at least two fresh reports, each pair of them is masked in four worlds, the other
evidence present, and the decision counts once as a joint change when the rule of §4 holds.
Every exclusion by a certified unit is checked by the independent checker (C3).
"""
from itertools import combinations

from protocol import rng
from protocol import tsp_coop as coop
from protocol import tsp_units as units
from protocol.tsp_checker import Checker

K = 3
CHECKS = 2
EVERY = 5                    # PR: every fifth decision both checks go to the circular rule
BEFORE_G7 = ("G3", "G4", "G5", "G5d", "G6")


def mask_of(cities):
    m = 0
    for c in cities:
        m |= 1 << c
    return m


class CoopRun:
    def __init__(self, model, order, seed, budget, start_tour, opt_walk=None, restarts=True):
        assert order in ("RR", "PR")
        self.m, self.order, self.seed, self.budget = model, order, seed, budget
        self.restarts = restarts
        self.restart_draws = [0] * K         # per constructor: attempts that drew the restart rule
        self.restarted = 0
        self.checker = Checker(model.data())
        U = self.tour_length(start_tour)
        assert U is not None, "the starting tour must be feasible"
        self.incumbent = (U, list(start_tour))
        self.U0 = U
        self.memo = {}
        self.memo_author = {}                # (mask, last, length, time) -> constructor
        self.cache = {}                      # (c, rest mask, j) -> [value, admitted at, constructor]
        self.ptr = {"RR": 0, "PR": 0, "PRrr": 0}
        self.openings = 0
        self.state = [None] * K              # per constructor: [prefix, length, time]
        self.last_close = [0] * K            # opening counter at each constructor's previous decision
        self.decisions = [0] * K
        self.ops = {"judgments": 0, "contributions": 0, "ranking": 0}
        self.excl = {u: 0 for u in units.ORDER}
        self.invalid, self.first_invalid = 0, None
        self.joint, self.two_fresh, self.forced_ends, self.attempts, self.tours = 0, 0, 0, 0, 0
        self.reproduced, self.replayed = 0, 0
        self.first_improvement = None
        self.curve = [[0, U]]
        self.examples = []

    # --- helpers -----------------------------------------------------------------------------------

    def tour_length(self, walk):
        m = self.m
        if sorted(walk) != list(range(m.N)) or walk[0] != 0:
            return None
        pos = {c: k for k, c in enumerate(walk)}
        if any(pos[p] > pos[q] for p, q in m.pairs):
            return None
        t = length = 0
        for a, b in zip(walk, walk[1:] + [0]):
            length += m.D[a][b]
            t = max(t + m.D[a][b], m.A[b])
            if t > m.B[b]:
                return None
        return length

    def key(self, prefix, c, j):
        rest = coop.rest_after(self.m, prefix, c)
        return (c, mask_of(rest), j)

    def value(self, prefix, c, j, masked=()):
        e = self.cache.get(self.key(prefix, c, j))
        if e is None or e[2] in masked:
            return self.m.min_in[j]
        return e[0]

    def bound(self, prefix, length, c, masked=()):
        rest = coop.rest_after(self.m, prefix, c)
        l2 = length + self.m.D[prefix[-1]][c]
        return l2 + sum(self.value(prefix, c, j, masked) for j in rest + [0])

    def terms(self, prefix, c, masked=()):
        rest = coop.rest_after(self.m, prefix, c)
        return [[j, self.value(prefix, c, j, masked)] for j in sorted(rest)] + [[0, self.value(prefix, c, 0, masked)]]

    def check(self, cert):
        self.excl[cert["unit"]] += 1
        ok, why = self.checker.check(cert)
        if not ok:
            self.invalid += 1
            if self.first_invalid is None:
                self.first_invalid = {"unit": cert["unit"], "prefix": list(cert["prefix"]),
                                      "ext": cert["ext"], "premise": cert["evidence"], "reason": why}

    # --- a decision ---------------------------------------------------------------------------------

    def judge_before_g7(self, prefix, length, t):
        """Candidates left by G3-G6, each exclusion checked."""
        seen = set(prefix)
        out = []
        for c in range(self.m.N):
            if c in seen:
                continue
            self.ops["judgments"] += 1
            certs = units.certificates(self.m, prefix, length, t, c, self.memo, None, "first",
                                       enabled=BEFORE_G7)
            if certs:
                self.check(certs[0])
            else:
                out.append(c)
        return out

    def judge_g7(self, prefix, length, t, cands):
        """Candidates whose bound stays below the incumbent; every exclusion is a checked G7."""
        U, walk = self.incumbent
        out = []
        for c in cands:
            ts = self.terms(prefix, c)
            l2 = length + self.m.D[prefix[-1]][c]
            if l2 + sum(e for _, e in ts) >= U:
                self.check({"unit": "G7", "prefix": list(prefix), "ext": c,
                            "evidence": {"U": U, "U_tour": list(walk), "terms": ts}})
            else:
                out.append(c)
        return out

    def missing(self, prefix, cands, j):
        """Open candidates whose continuation j enters and lacks j's contribution."""
        out = []
        for c in cands:
            if c == j:
                continue
            rest = coop.rest_after(self.m, prefix, c)
            if (j == 0 or j in rest) and self.key(prefix, c, j) not in self.cache:
                out.append(c)
        return out

    def circular(self, prefix, cands, name, k):
        chosen, n = [], self.m.N
        for step in range(n):
            j = (self.ptr[name] + step) % n
            self.ops["ranking"] += 1
            if j not in prefix[1:] and self.missing(prefix, cands, j):
                chosen.append(j)
                if len(chosen) == k:
                    self.ptr[name] = (j + 1) % n
                    return chosen
        return chosen

    def priority(self, prefix, length, cands):
        U = self.incumbent[0]
        ranked = sorted(cands, key=lambda c: (U - self.bound(prefix, length, c), c))
        self.ops["ranking"] += len(cands)
        chosen = []
        for c in ranked:
            rest = set(coop.rest_after(self.m, prefix, c))
            pool = rest | {c}
            need = [j for j in sorted(rest) + [0] if j not in chosen and self.missing(prefix, [c], j)]
            self.ops["ranking"] += len(need)

            def rises(j):
                best = self.m.min_in[j]
                return all(i not in pool for i in range(self.m.N) if i != j and self.m.D[i][j] == best)
            start = self.ptr["PR"]
            need.sort(key=lambda j: (not rises(j), (j - start) % self.m.N))
            for j in need:
                chosen.append(j)
                if len(chosen) == CHECKS:
                    self.ptr["PR"] = (j + 1) % self.m.N
                    return chosen
        if len(chosen) < CHECKS:
            for j in self.circular(prefix, cands, "PR", CHECKS - len(chosen)):
                if j not in chosen:
                    chosen.append(j)
        return chosen

    def compute(self, prefix, cands, j, k):
        for c in self.missing(prefix, cands, j):
            e = coop.contribution(self.m, prefix, c, j)
            self.ops["contributions"] += 1
            if e is not None:
                self.cache[self.key(prefix, c, j)] = [e, self.openings, k]

    def fresh_reports(self, prefix, cands, k):
        """{producer city: {candidate: value}} admitted after k's previous decision, with at least
        one contribution above its static default."""
        out = {}
        for c in cands:
            for j in coop.rest_after(self.m, prefix, c) + [0]:
                e = self.cache.get(self.key(prefix, c, j))
                if e and e[1] > self.last_close[k]:
                    out.setdefault(j, {})[c] = e[0]
        return {j: rep for j, rep in out.items() if any(v > self.m.min_in[j] for v in rep.values())}

    def world(self, prefix, length, cands, masked_producers, r):
        """The accepted city when the reports of masked_producers are absent."""
        U = self.incumbent[0]
        eligible = [c for c in cands if self.bound_masked(prefix, length, c, masked_producers) < U]
        return (eligible[rng.uniform_index(r, len(eligible))] if eligible else None), eligible

    def bound_masked(self, prefix, length, c, producers):
        rest = coop.rest_after(self.m, prefix, c)
        l2 = length + self.m.D[prefix[-1]][c]
        total = 0
        for j in rest + [0]:
            e = self.cache.get(self.key(prefix, c, j))
            total += self.m.min_in[j] if (e is None or j in producers) else e[0]
        return l2 + total

    def decide(self, k):
        prefix, length, t = self.state[k]
        self.openings += 1
        self.decisions[k] += 1
        dec = self.decisions[k]
        before = self.judge_before_g7(prefix, length, t)
        opened = self.judge_g7(prefix, length, t, before)
        if opened:
            if self.order == "PR" and self.openings % EVERY != 0:
                checks = self.priority(prefix, length, opened)
            else:
                checks = self.circular(prefix, opened, "PRrr" if self.order == "PR" else "RR", CHECKS)
            for j in checks:
                self.compute(prefix, opened, j, k)
            opened = self.judge_g7(prefix, length, t, opened)
        r = rng.draw(self.seed, "construct", k, dec)
        choice = opened[rng.uniform_index(r, len(opened))] if opened else None
        # the four worlds (§4), on the candidates G3-G6 leave
        fresh = self.fresh_reports(prefix, before, k)
        if len(fresh) >= 2:
            self.two_fresh += 1
            full, _ = self.world(prefix, length, before, (), r)
            self.replayed += 1
            self.reproduced += int(full == choice)
            counted = False
            for j1, j2 in combinations(sorted(fresh), 2):
                w0, _ = self.world(prefix, length, before, (j1, j2), r)
                w1, _ = self.world(prefix, length, before, (j2,), r)
                w2, _ = self.world(prefix, length, before, (j1,), r)
                w3, el3 = self.world(prefix, length, before, (), r)
                if (not counted and w0 is not None and w0 == w1 == w2 and w3 is not None
                        and w3 != w0 and w0 not in el3):
                    counted = True
                    if len(self.examples) < 5:
                        self.examples.append({"constructor": k, "decision": dec, "opening": self.openings,
                                              "prefix": list(prefix), "reports": [j1, j2],
                                              "worlds": [w0, w1, w2, w3]})
            self.joint += int(counted)
        self.last_close[k] = self.openings
        return choice

    # --- the run -----------------------------------------------------------------------------------

    def start(self, k):
        """The state an attempt of constructor k starts from (Amendment 1): with probability 1/2,
        by a C2 draw of the stream "restart", a prefix of the incumbent whose number of cities r is
        drawn uniformly from N//4 .. 3N//4, the rule of G15 in tsp_engine; otherwise the depot."""
        m = self.m
        if not self.restarts:
            return [[0], 0, 0]
        a = self.restart_draws[k]
        self.restart_draws[k] += 1
        if rng.choose(rng.draw(self.seed, "restart", k, a, 0), [1, 1]) != 0:
            return [[0], 0, 0]
        N = m.N
        r = N // 4 + rng.uniform_index(rng.draw(self.seed, "restart", k, a, 1), (3 * N) // 4 - N // 4 + 1)
        prefix, length, t = [0], 0, 0
        for c in self.incumbent[1][1:r]:
            length, t = length + m.D[prefix[-1]][c], max(t + m.D[prefix[-1]][c], m.A[c])
            prefix.append(c)
        self.restarted += 1
        return [prefix, length, t]

    def step(self, k):
        m = self.m
        if self.state[k] is None:
            self.state[k] = self.start(k)
            self.attempts += 1
        prefix, length, t = self.state[k]
        c = self.decide(k)
        if c is None:
            self.forced_ends += 1
            self.state[k] = None
            return
        length, t = length + m.D[prefix[-1]][c], max(t + m.D[prefix[-1]][c], m.A[c])
        prefix = prefix + [c]
        mask = mask_of(prefix)
        before = {tuple(x[:2]) for x in self.memo.get((mask, c), [])}
        units.remember(self.memo, prefix, length, t)
        for x in self.memo.get((mask, c), []):
            if tuple(x[:2]) not in before:
                self.memo_author[(mask, c, x[0], x[1])] = k
        self.state[k] = [prefix, length, t]
        if len(prefix) == m.N:
            L = self.tour_length(prefix)
            self.state[k] = None
            if L is not None:
                self.tours += 1
                if L < self.incumbent[0]:
                    self.incumbent = (L, list(prefix))
                    self.curve.append([self.openings, L])
                    if self.first_improvement is None:
                        self.first_improvement = self.openings

    def run(self):
        k = 0
        while self.openings < self.budget:
            self.step(k)
            k = (k + 1) % K
        return self.result()

    def result(self):
        per1000 = 1000 * self.joint / self.openings if self.openings else 0
        return {"order": self.order, "seed": self.seed, "openings": self.openings, "ops": self.ops,
                "joint_changes": self.joint, "joint_per_1000": per1000,
                "decisions_with_two_fresh": self.two_fresh, "forced_ends": self.forced_ends,
                "attempts": self.attempts, "restarted": self.restarted, "tours": self.tours, "start": self.U0,
                "best": self.incumbent[0], "best_walk": self.incumbent[1],
                "first_improvement": self.first_improvement, "curve": self.curve,
                "exclusions": self.excl, "checks": self.checker.checked, "invalid": self.invalid,
                "first_invalid": self.first_invalid, "replays": self.replayed,
                "reproduced": self.reproduced, "examples": self.examples}
