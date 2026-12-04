"""The native agents of tsp-zero (DESIGN.md §5 and Amendment 1); not executed by ZTES.

Every run of §8 executes here; seeds 1-3 of every variant also run in ZTES and must agree event for
event. An evaluation is one candidate extension that is judged (DESIGN.md §7).

Variants (DESIGN.md §5):
  A0   draws only
  A1   + certified units: G4 precedence, G3 arcs infeasible by windows, G5 late prefix and, built
       upon it by derivation, a city that no path can still reach in time; G6 dominance (strict);
       G7 the incumbent bound
  A1-  A1 without the units of the windows (G3, G5 and its derivation): the W of the yield of H-W
  A2   A1 + empirical units used only to weight choices: G13 arcs of the best recorded tours, and
       G12 arcs at which attempts repeatedly fail
  A3   A2 + the agent: an empirical unit is active only with recorded support above its threshold,
       and on saturation (G15) the agent changes abstraction: half of the attempts then start from a
       prefix of the incumbent
  A4   A3 with k constructors sharing one library (k = 1, 3, 6), interleaved attempt by attempt
  A5   A1 + one unit that is not certified, allowed to exclude: arcs in the longest fifth of their row
  VNS  the reference: VNS on the moves, value and statuses of vns-tw, at the same budget (vns.py)

Constants of the empirical units and of the agent are fixed here, before any main run.

    python examples/tsp-zero/prototype.py --variant A3 --seed 1 --budget 1000000 --width 750
"""
import argparse
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
G = {}
exec((ROOT / "library" / "general.py").read_text(encoding="utf8"), G)

GOOD = 10            # G13: the best recorded tours that count as good
BETA = 4             # G13: weight 1 + BETA * share of good tours that use the arc
GAMMA = 4            # G12: weight 1 / (1 + GAMMA * failure rate of the arc)
SUPPORT_G13 = 2      # A3: a G13 unit is active with support in at least 2 good tours
USES_G12 = 20        # A3: a G12 unit is active after 20 uses of its arc ...
RATE_G12 = (1, 2)    # ... and a failure rate of at least 1/2
SATURATION = 50000   # G15: no new incumbent within this many evaluations
LONG = (4, 5)        # A5: arcs above the 4/5 quantile of their row


def load(width):
    fam = json.loads((HERE / "family.json").read_text(encoding="utf8"))
    D = json.loads((ROOT / "examples" / "vns-tw" / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    inst = [x for x in fam["instances"] if x["half_width"] == width][0]
    ref = inst.get("reference") or {}
    return D, inst["A"], inst["B"], fam["PAIRS"], len(D), ref.get("length"), ref.get("walk")


def shortest_paths(D, N):
    sp = [row[:] for row in D]
    for k in range(N):
        for i in range(N):
            for j in range(N):
                if sp[i][k] + sp[k][j] < sp[i][j]:
                    sp[i][j] = sp[i][k] + sp[k][j]
    return sp


class Agent:
    def __init__(self, variant, seed, D, A, B, PAIRS, N, k=1):
        self.v = variant
        self.certified = variant != "A0"
        self.windows = variant not in ("A0", "A1-")
        self.empirical = variant in ("A2", "A3", "A4")
        self.agent = variant in ("A3", "A4")
        self.k = k
        self.rngs = [random.Random(seed * 1000 + i) for i in range(k)]
        self.D, self.A, self.B, self.PAIRS, self.N = D, A, B, PAIRS, N
        must = G["precedence_closure"](PAIRS, N)
        self.pairs_closed = [[a, b] for a in range(N) for b in range(N) if must[a][b]]
        self.SP = shortest_paths(D, N)
        self.min_in = [min(D[s][c] for s in range(N) if s != c) for c in range(N)]
        self.long = set()
        if variant == "A5":
            for i in range(N):
                row = sorted(D[i][j] for j in range(N) if j != i)
                cut = row[(len(row) * LONG[0]) // LONG[1]]
                self.long |= {(i, j) for j in range(N) if j != i and D[i][j] > cut}
        # the units published at recognition: W_R of the yield (DESIGN.md §6, Amendment 1)
        self.recognized = (1 + len(self.pairs_closed)) if self.certified else 0
        if self.windows:
            self.recognized += 3 + sum(1 for i in range(N) for j in range(N)
                                       if i != j and G["arc_infeasible"](A, B, D, i, j))
        self.memo = {}
        self.good = []                       # [length, walk] of the best recorded tours
        self.uses, self.fails = {}, {}       # G12 counts per arc
        self.incumbent, self.best, self.last_gain = None, None, 0
        self.saturated = False
        self.evals = self.checks = self.attempts = self.feasible = 0
        self.first_feasible = None
        self.excl = {"G3": 0, "G4": 0, "G5": 0, "G5d": 0, "G6": 0, "G7": 0, "A5": 0}
        self.curve = []

    def excluded(self, mask, last, length, t, c):
        D, A, B = self.D, self.A, self.B
        self.checks += 1
        if self.windows and G["arc_infeasible"](A, B, D, last, c):
            return "G3"
        if any(p[1] == c and not (mask >> p[0]) & 1 for p in self.pairs_closed):
            return "G4"
        if (last, c) in self.long:
            return "A5"
        t2 = max(t + D[last][c], A[c])
        mask2 = mask | (1 << c)
        if self.windows:
            if t2 > B[c]:
                return "G5"
            for j in range(self.N):
                if not (mask2 >> j) & 1 and max(t2 + self.SP[c][j], A[j]) > B[j]:
                    return "G5d"
        l2 = length + D[last][c]
        for x in self.memo.get((mask2, c), ()):
            if x[0] <= l2 and x[1] <= t2 and (x[0] < l2 or x[1] < t2):
                return "G6"
        if self.incumbent is not None:
            rest = [j for j in range(self.N) if not (mask2 >> j) & 1]
            if G["cannot_beat"](l2, sum(self.min_in[j] for j in rest) + self.min_in[0], self.incumbent):
                return "G7"
        return None

    def remember(self, mask, last, length, t):
        key = (mask, last)
        xs = [x for x in self.memo.get(key, []) if not (length <= x[0] and t <= x[1])]
        if not any(x[0] <= length and x[1] <= t for x in xs):
            xs.append([length, t])
        self.memo[key] = xs

    def weight(self, i, j):
        w = 1.0
        if self.good:
            s = sum(1 for g in self.good if (i, j) in g[2])
            if not self.agent or s >= SUPPORT_G13:
                w *= 1 + BETA * s / len(self.good)
        u, f = self.uses.get((i, j), 0), self.fails.get((i, j), 0)
        if u:
            if not self.agent or (u >= USES_G12 and f * RATE_G12[1] >= RATE_G12[0] * u):
                w /= 1 + GAMMA * f / u
        return w

    def attempt(self, rng, budget):
        D, A, B, N = self.D, self.A, self.B, self.N
        prefix, mask, length, t = [0], 1, 0, 0
        if self.saturated and self.best and rng.random() < 0.5:
            r = rng.randint(N // 4, (3 * N) // 4)
            for c in self.best[1:r]:          # a prefix of the incumbent, as the agent decided
                t = max(t + D[prefix[-1]][c], A[c])
                length += D[prefix[-1]][c]
                prefix.append(c)
                mask |= 1 << c
        self.attempts += 1
        taken = []
        while len(prefix) < N and self.evals < budget:
            rest = [c for c in range(N) if not (mask >> c) & 1]
            if self.certified:
                cands = []
                for c in rest:
                    why = self.excluded(mask, prefix[-1], length, t, c)
                    if why:
                        self.excl[why] += 1
                    else:
                        cands.append(c)
                if not cands:
                    self.fail(taken)
                    return None
                if self.empirical:
                    ws = [self.weight(prefix[-1], c) for c in cands]
                    c = rng.choices(cands, weights=ws)[0]
                else:
                    c = rng.choice(cands)
            else:
                order = rest[:]
                rng.shuffle(order)
                c = None
                for x in order:                   # a premature city waits (not_yet): refused
                    self.evals += 1
                    if not any(p[1] == x and not (mask >> p[0]) & 1 for p in self.PAIRS):
                        c = x
                        break
                    if self.evals >= budget:
                        return None
                if c is None:
                    return None
                self.evals -= 1
            self.evals += 1
            taken.append((prefix[-1], c))
            t = max(t + D[prefix[-1]][c], A[c])
            length += D[prefix[-1]][c]
            prefix.append(c)
            mask |= 1 << c
            if t > B[c]:
                self.fail(taken)
                return None                       # late: false, the attempt ends
            if self.certified:
                self.remember(mask, c, length, t)
        if len(prefix) < N:
            return None
        t = max(t + D[prefix[-1]][0], A[0])
        if t > B[0]:
            self.fail(taken)
            return None
        self.count(taken, False)
        return prefix, length + D[prefix[-1]][0]

    def fail(self, taken):
        self.count(taken, True)

    def count(self, taken, failed):
        if not self.empirical:
            return
        for a in taken:
            self.uses[a] = self.uses.get(a, 0) + 1
        if failed and taken:
            self.fails[taken[-1]] = self.fails.get(taken[-1], 0) + 1

    def record(self, walk, length):
        self.feasible += 1
        if self.first_feasible is None:
            self.first_feasible = self.evals
        if self.empirical:
            arcs = {(walk[i], walk[(i + 1) % len(walk)]) for i in range(len(walk))}
            if not any(g[1] == walk for g in self.good):
                self.good = sorted(self.good + [[length, walk, arcs]], key=lambda g: g[0])[:GOOD]
        if self.incumbent is None or length < self.incumbent:
            self.incumbent, self.best, self.last_gain = length, walk, self.evals
            self.curve.append([self.evals, length])

    def run(self, budget, opt):
        i = 0
        while self.evals < budget:
            got = self.attempt(self.rngs[i % self.k], budget)
            i += 1
            if got:
                self.record(*got)
                if got[1] == opt:
                    break
            if self.agent and not self.saturated and self.evals - self.last_gain > SATURATION:
                self.saturated = True
        return self


def optimum_kept(agent, opt_walk, opt):
    """No certified exclusion removes the optimal tour: its prefixes against the final exclusions of
    G3-G5 and G7 (G6 may remove it only for a prefix at least as good; A5 is allowed to remove it)."""
    if not opt_walk:
        return None
    D, A, N = agent.D, agent.A, agent.N
    mask, length, t, hits = 1, 0, 0, []
    for k in range(1, N):
        c = opt_walk[k]
        why = agent.excluded(mask, opt_walk[k - 1], length, t, c) if agent.certified else None
        if why and why != "G6" and not (why == "G7" and agent.incumbent == opt):
            hits.append([k, c, why])
        t = max(t + D[opt_walk[k - 1]][c], A[c])
        length += D[opt_walk[k - 1]][c]
        mask |= 1 << c
    return hits


def run(variant, seed, budget, width=750, k=1):
    D, A, B, PAIRS, N, opt, opt_walk = load(width)
    ag = Agent(variant, seed, D, A, B, PAIRS, N, k).run(budget, opt)
    return {"variant": variant, "k": k, "seed": seed, "width": width, "budget": budget,
            "evals": ag.evals, "attempts": ag.attempts, "feasible": ag.feasible,
            "first_feasible": ag.first_feasible, "best": ag.incumbent, "optimum": opt,
            "gap_permille": None if ag.incumbent is None or not opt else (ag.incumbent - opt) * 1000 // opt,
            "curve": ag.curve, "checks": ag.checks, "recognized": ag.recognized,
            "exclusions": ag.excl, "saturated": ag.saturated,
            "optimum_removed_by": optimum_kept(ag, opt_walk, opt)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="A1")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--budget", type=int, default=100000)
    ap.add_argument("--width", default="750")
    ap.add_argument("--k", type=int, default=1)
    a = ap.parse_args()
    w = None if a.width == "none" else int(a.width)
    print(json.dumps(run(a.variant, a.seed, a.budget, w, a.k)))
