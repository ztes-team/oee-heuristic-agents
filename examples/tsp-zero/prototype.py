"""A native prototype of the tsp-zero agents, for the pilot of DESIGN.md §8 (not executed by ZTES).

It runs the constructors of A0 (draws only) and A1 (certified units) on the instance of vns-tw,
counts evaluations as DESIGN.md §7 defines them (a candidate extension that is judged), and checks
every certified exclusion against the known optimal tour. Its purpose is to fix the budget of
evaluations and the granularity of events before the example is written in ZTES; its numbers are
not results of the preregistered runs.

    python examples/tsp-zero/prototype.py --variant A1 --seed 1 --budget 100000
"""
import argparse
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
G = {}
exec((ROOT / "library" / "general.py").read_text(encoding="utf8"), G)


def load(half_width=None):
    d = json.loads((ROOT / "examples" / "vns-tw" / "system.json").read_text(encoding="utf8"))["constants"]
    opt = json.loads((ROOT / "examples" / "vns-tw" / "optima.json").read_text(encoding="utf8"))["deterministic"]
    return d["D"], d["A"], d["B"], d["PAIRS"], d["N"], opt["length"], opt["walk"]


def shortest_paths(D, N):
    """All-pairs shortest travel times (Floyd-Warshall): the earliest a city can be reached."""
    sp = [row[:] for row in D]
    for k in range(N):
        for i in range(N):
            for j in range(N):
                if sp[i][k] + sp[k][j] < sp[i][j]:
                    sp[i][j] = sp[i][k] + sp[k][j]
    return sp


class Agent:
    def __init__(self, variant, seed, D, A, B, PAIRS, N):
        self.v, self.rng = variant, random.Random(seed)
        self.D, self.A, self.B, self.PAIRS, self.N = D, A, B, PAIRS, N
        self.must = G["precedence_closure"](PAIRS, N)
        self.pairs_closed = [[a, b] for a in range(N) for b in range(N) if self.must[a][b]]
        self.SP = shortest_paths(D, N)
        self.min_in = [min(D[s][c] for s in range(N) if s != c) for c in range(N)]
        self.memo = {}                       # G6: (mask, last) -> nondominated [length, time]
        self.incumbent, self.best = None, None
        self.evals = self.checks = self.attempts = self.feasible = 0
        self.excl = {"G3": 0, "G4": 0, "G5": 0, "G5d": 0, "G6": 0, "G7": 0}
        self.curve = []

    # certified exclusions of an extension (A1); each returns the unit that excludes, or None
    def excluded(self, prefix, mask, length, t, c):
        D, A, B = self.D, self.A, self.B
        last = prefix[-1]
        self.checks += 1
        if G["arc_infeasible"](A, B, D, last, c):
            return "G3"
        if any(p[1] == c and not (mask >> p[0]) & 1 for p in self.pairs_closed):
            return "G4"
        t2 = max(t + D[last][c], A[c])
        if t2 > B[c]:
            return "G5"
        mask2 = mask | (1 << c)
        # a city still to visit that cannot be reached in time even by a shortest path (G5, derived)
        for j in range(self.N):
            if not (mask2 >> j) & 1 and max(t2 + self.SP[c][j], A[j]) > B[j]:
                return "G5d"
        l2 = length + D[last][c]
        for x in self.memo.get((mask2, c), ()):
            if x[0] <= l2 and x[1] <= t2 and (x[0] < l2 or x[1] < t2):
                return "G6"
        if self.incumbent is not None:
            rest = [j for j in range(self.N) if not (mask2 >> j) & 1]
            bound = sum(self.min_in[j] for j in rest) + self.min_in[0]
            if G["cannot_beat"](l2, bound, self.incumbent):
                return "G7"
        return None

    def remember(self, mask, last, length, t):
        key = (mask, last)
        xs = [x for x in self.memo.get(key, []) if not (length <= x[0] and t <= x[1])]
        if not any(x[0] <= length and x[1] <= t for x in xs):
            xs.append([length, t])
        self.memo[key] = xs

    def attempt(self, budget):
        D, A, B, N = self.D, self.A, self.B, self.N
        prefix, mask, length, t = [0], 1, 0, 0
        self.attempts += 1
        while len(prefix) < N and self.evals < budget:
            rest = [c for c in range(N) if not (mask >> c) & 1]
            if self.v == "A1":
                cands = []
                for c in rest:
                    why = self.excluded(prefix, mask, length, t, c)
                    if why:
                        self.excl[why] += 1
                    else:
                        cands.append(c)
                if not cands:
                    return None                       # dead end: every extension excluded
                c = self.rng.choice(cands)
            else:
                order = rest[:]
                self.rng.shuffle(order)
                c = None
                for x in order:                       # a premature city waits (not_yet): refused
                    self.evals += 1
                    if not any(p[1] == x and not (mask >> p[0]) & 1 for p in self.PAIRS):
                        c = x
                        break
                    if self.evals >= budget:
                        return None
                if c is None:
                    return None
                self.evals -= 1                       # the admitted one is counted below
            self.evals += 1
            t = max(t + D[prefix[-1]][c], A[c])
            length += D[prefix[-1]][c]
            prefix.append(c)
            mask |= 1 << c
            if t > B[c]:
                return None                           # late: false, the attempt ends
            if self.v == "A1":
                self.remember(mask, c, length, t)
        if len(prefix) < N:
            return None
        t = max(t + D[prefix[-1]][0], A[0])
        if t > B[0]:
            return None
        return prefix, length + D[prefix[-1]][0]

    def run(self, budget, opt):
        while self.evals < budget:
            got = self.attempt(budget)
            if got:
                self.feasible += 1
                if self.incumbent is None or got[1] < self.incumbent:
                    self.incumbent, self.best = got[1], got[0]
                    self.curve.append([self.evals, got[1]])
                    if got[1] == opt:
                        break
        return self


def optimum_kept(agent, opt_walk, opt):
    """No certified exclusion removes the optimal tour: replay its prefixes against the final
    exclusions of G3-G5 and G7 (G6 may remove it only in favour of a prefix at least as good)."""
    D, A, N = agent.D, agent.A, agent.N
    mask, length, t, hits = 1, 0, 0, []
    for k in range(1, N):
        c = opt_walk[k]
        why = agent.excluded(opt_walk[:k], mask, length, t, c)
        if why and why != "G6" and not (why == "G7" and agent.incumbent == opt):
            hits.append([k, c, why])
        t = max(t + D[opt_walk[k - 1]][c], A[c])
        length += D[opt_walk[k - 1]][c]
        mask |= 1 << c
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="A1")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--budget", type=int, default=100000)
    a = ap.parse_args()
    D, A, B, PAIRS, N, opt, opt_walk = load()
    ag = Agent(a.variant, a.seed, D, A, B, PAIRS, N).run(a.budget, opt)
    out = {"variant": a.variant, "seed": a.seed, "budget": a.budget, "evals": ag.evals,
           "attempts": ag.attempts, "feasible": ag.feasible, "best": ag.incumbent,
           "gap_permille": None if ag.incumbent is None else (ag.incumbent - opt) * 1000 // opt,
           "curve": ag.curve, "checks": ag.checks, "exclusions": ag.excl,
           "optimum_removed_by": optimum_kept(ag, opt_walk, opt) if a.variant == "A1" else []}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
