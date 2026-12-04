"""Sharing against isolation in tsp-zero (DESIGN.md, Amendment 2). Not executed by ZTES.

Two arms, at the same total budget of evaluations as A4 and with the same draws:

  A4      k constructors sharing one library (as in prototype.py), traced: every certified exclusion
          of G6 and G7 is attributed to the constructor that published the unit behind it, and every
          improvement of the incumbent to the units it was built upon. The tracing adds bookkeeping
          only; the run is the same run, and its result must equal that of prototype.py.
  A4-iso  k constructors, each with its own library and its own incumbent, interleaved attempt by
          attempt as in A4; the result is the best of the k. Saturation (G15) is judged for each
          on the clock of the whole run, as in A4.

Constructor i draws from random.Random(seed * 1000 + i) in both arms, so the comparison is paired.

Provenance (A4 only; none by construction in A4-iso). A unit of G6 is a recorded prefix, a unit of
G7 the incumbent; its authors are the constructors whose attempts its evidence comes from (Traced).
  provenance       the exclusions of G6 and G7 by the kind of the unit behind them: own (derived from
                   attempts of the constructor that uses it), other (derived from another's), joint
                   (derived from the attempts of two constructors or more);
  built_on_others  improvements of the incumbent made in an attempt that used another's or a joint
                   unit, or started from a prefix of another's incumbent;
  joint_tours      improvements whose tour was itself derived jointly.

    python examples/tsp-zero/parallel.py --arm A4-iso --k 3 --seed 1 --budget 1000000
    python examples/tsp-zero/parallel.py --batch --out parallel.jsonl --workers 2
"""
import argparse
import importlib.util
import json
import multiprocessing as mp
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent


def proto():
    s = importlib.util.spec_from_file_location("proto", HERE / "prototype.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


P = proto()


class Traced(P.Agent):
    """A4 with the authors of every unit of G6 and G7 kept beside it.

    The authors of a recorded prefix are the constructor whose attempt wrote it and, when that
    attempt started from a prefix of the incumbent, the authors of the incumbent; the authors of an
    incumbent are those of the attempt that found it. A unit with one author who is not the current
    constructor is another's; a unit with two authors or more was derived jointly."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.cur = 0
        self.authors = {}                 # (mask, last, length, time) -> frozenset of constructors
        self.best_authors = frozenset()
        self.start = frozenset()          # authors of the incumbent prefix the attempt started from
        self.prov = {"G6": {"own": 0, "other": 0, "joint": 0}, "G7": {"own": 0, "other": 0, "joint": 0}}
        self.improvements = self.built_on_others = self.joint_tours = 0
        self.tracing = True
        self.first = False
        self.foreign = False

    def mine(self):
        return frozenset({self.cur}) | self.start

    def classify(self, who):
        if len(who) >= 2:
            return "joint"
        return "own" if who == frozenset({self.cur}) else "other"

    def excluded(self, mask, last, length, t, c):
        why = super().excluded(mask, last, length, t, c)
        if not self.tracing:
            return why
        if self.first:
            self.first = False
            if mask != 1:                 # the attempt starts from a prefix of the incumbent
                self.start = self.best_authors
                if self.start - {self.cur}:
                    self.foreign = True
        who = None
        if why == "G6":
            t2 = max(t + self.D[last][c], self.A[c])
            l2 = length + self.D[last][c]
            mask2 = mask | (1 << c)
            for x in self.memo.get((mask2, c), ()):
                if x[0] <= l2 and x[1] <= t2 and (x[0] < l2 or x[1] < t2):
                    who = self.authors.get((mask2, c, x[0], x[1]), frozenset({self.cur}))
                    break
        elif why == "G7":
            who = self.best_authors
        if who:
            kind = self.classify(who)
            self.prov[why][kind] += 1
            if kind != "own":
                self.foreign = True
        return why

    def remember(self, mask, last, length, t):
        super().remember(mask, last, length, t)
        if [length, t] in self.memo[(mask, last)]:     # appended now: an equal entry is replaced
            self.authors[(mask, last, length, t)] = self.mine()

    def attempt(self, rng, budget):
        self.first, self.foreign, self.start = True, False, frozenset()
        return super().attempt(rng, budget)

    def record(self, walk, length):
        better = self.incumbent is None or length < self.incumbent
        super().record(walk, length)
        if better:
            self.improvements += 1
            self.built_on_others += 1 if self.foreign else 0
            self.joint_tours += 1 if len(self.mine()) >= 2 else 0
            self.best_authors = self.mine()

    def run(self, budget, opt):
        i = 0
        while self.evals < budget:
            self.cur = i % self.k
            got = self.attempt(self.rngs[self.cur], budget)
            i += 1
            if got:
                self.record(*got)
                if got[1] == opt:
                    break
            if self.agent and not self.saturated and self.evals - self.last_gain > P.SATURATION:
                self.saturated = True
        self.tracing = False
        return self


def isolated(seed, k, budget, D, A, B, PAIRS, N, opt):
    """k agents of A4, each alone, interleaved attempt by attempt; the budget is their total."""
    agents = []
    for i in range(k):
        ag = P.Agent("A4", seed, D, A, B, PAIRS, N, 1)
        ag.rngs = [random.Random(seed * 1000 + i)]
        agents.append(ag)
    total, i, first, curve, best = 0, 0, None, [], None
    gain = [0] * k                        # the total at each agent's last improvement: one clock
    while total < budget:
        ag = agents[i % k]
        before = ag.evals
        got = ag.attempt(ag.rngs[0], ag.evals + budget - total)
        total += ag.evals - before
        if got:
            if ag.incumbent is None or got[1] < ag.incumbent:
                gain[i % k] = total
            ag.record(*got)
            if first is None:
                first = total
            if best is None or got[1] < best:
                best = got[1]
                curve.append([total, best])
            if got[1] == opt:
                break
        if not ag.saturated and total - gain[i % k] > P.SATURATION:
            ag.saturated = True
        i += 1
    return agents, total, first, curve, best


def run(arm, seed, budget, k, width=750):
    D, A, B, PAIRS, N, opt, opt_walk = P.load(width)
    out = {"variant": arm, "k": k, "seed": seed, "width": width, "budget": budget, "optimum": opt}
    if arm == "A4":
        ag = Traced("A4", seed, D, A, B, PAIRS, N, k).run(budget, opt)
        out.update({"evals": ag.evals, "attempts": ag.attempts, "feasible": ag.feasible,
                    "first_feasible": ag.first_feasible, "best": ag.incumbent, "curve": ag.curve,
                    "exclusions": ag.excl, "provenance": ag.prov,
                    "improvements": ag.improvements, "built_on_others": ag.built_on_others,
                    "joint_tours": ag.joint_tours})
    else:
        agents, total, first, curve, best = isolated(seed, k, budget, D, A, B, PAIRS, N, opt)
        out.update({"evals": total, "attempts": sum(a.attempts for a in agents),
                    "feasible": sum(a.feasible for a in agents), "first_feasible": first,
                    "best": best, "curve": curve,
                    "exclusions": {u: sum(a.excl[u] for a in agents) for u in agents[0].excl},
                    "improvements": len(curve), "built_on_others": 0, "joint_tours": 0})
    best = out["best"]
    out["gap_permille"] = None if best is None or not opt else (best - opt) * 1000 // opt
    return out


def jobs(budget):
    return [{"variant": arm, "k": k, "seed": s, "budget": budget}
            for s in range(1, 21) for k in (3, 6) for arm in ("A4-iso", "A4")]


def work(j):
    r = run(j["variant"], j["seed"], j["budget"], j["k"])
    r["set"] = "parallel"
    return r


def batch(out, workers, budget):
    path = Path(out)
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            done.add((r["variant"], r["k"], r["seed"], r["budget"]))
    todo = [j for j in jobs(budget) if (j["variant"], j["k"], j["seed"], j["budget"]) not in done]
    print(len(done), "done,", len(todo), "to run", flush=True)
    with mp.Pool(workers) as pool, path.open("a", encoding="utf8") as f:
        for r in pool.imap_unordered(work, todo):
            f.write(json.dumps(r) + "\n")
            f.flush()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["A4", "A4-iso"], default="A4-iso")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--budget", type=int, default=1000000)
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--out", default=str(HERE / "parallel.jsonl"))
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if a.batch:
        batch(a.out, a.workers, a.budget)
    else:
        print(json.dumps(run(a.arm, a.seed, a.budget, a.k)))
