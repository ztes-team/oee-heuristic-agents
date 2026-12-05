"""The native engine of tsp-anomaly (design, §3–§5), shared with tsp-coop for its units.

One constructor builds tours city by city from the depot. At each decision it judges every
unvisited city against the units in force (one operation each, protocol-common C1); every
exclusion by a certified unit is checked at once by the independent checker (C3); a city is drawn
from the open ones by a counter-based draw (C2). An attempt ends with a tour, with no open city, or
late (in the arms without the units of the windows). The run stops when its operations reach the
budget.

Arms (design, §4): Z0 draws only; Z1-W precedence; Z1 + the units of the windows; Z2 + dominance
and the incumbent bound; Z3 + empirical patterns; Z4a + thresholds of support; Z4b Z3 + the change
of abstraction on saturation; Z4 Z3 + both; Z5 Z1 + an uncertified exclusion.

On the decisions chosen by the sampling of C6 the engine also evaluates every unit on every
candidate (C7) and recomputes the decision without each class of units, with the same draw. The
sampling consumes no draw and changes nothing in the run; a test shows it.
"""
import fractions
import json
import math

from protocol import rng
from protocol import tsp_units as units
from protocol.tsp_checker import Checker

# constants of tsp-zero (prototype.py), fixed before its main runs
GOOD = 10
BETA = 4
GAMMA = 4
SUPPORT_G13 = 2
USES_G12 = 20
RATE_G12 = (1, 2)
SATURATION = 50000          # evaluations, i.e. cities chosen, without a new incumbent
LONG = (4, 5)
SNAPSHOT = 100000           # operations between snapshots of the library
BLOCK = 1000                # decisions per block of the sampling (C6)

WINDOWS = ("G3", "G5", "G5d")
CLASSES = {"windows": WINDOWS, "precedence": ("G4",), "dominance": ("G6",), "bound": ("G7",)}


class Arm:
    def __init__(self, name, units_=(), draws_only=False, empirical=False, thresholds=False,
                 saturation=False, uncertified=False):
        self.name, self.units = name, tuple(units_)
        self.draws_only, self.empirical = draws_only, empirical
        self.thresholds, self.saturation, self.uncertified = thresholds, saturation, uncertified


W = ("G3", "G4", "G5", "G5d")
ALL = W + ("G6", "G7")
ARMS = {
    "Z0": Arm("Z0", (), draws_only=True),
    "Z1-W": Arm("Z1-W", ("G4",)),
    "Z1": Arm("Z1", W),
    "Z2": Arm("Z2", ALL),
    "Z3": Arm("Z3", ALL, empirical=True),
    "Z4a": Arm("Z4a", ALL, empirical=True, thresholds=True),
    "Z4b": Arm("Z4b", ALL, empirical=True, saturation=True),
    "Z4": Arm("Z4", ALL, empirical=True, thresholds=True, saturation=True),
    "Z5": Arm("Z5", W, uncertified=True),
}


def integer_weights(fracs):
    """Rational weights brought to one denominator (C2)."""
    den = 1
    for f in fracs:
        den = den * f.denominator // math.gcd(den, f.denominator)
    return [int(f * den) for f in fracs]


class Run:
    def __init__(self, model, arm, seed, budget, opt=None, opt_walk=None, sample=True, trace=None):
        self.m, self.arm, self.seed, self.budget = model, arm, seed, budget
        self.opt, self.opt_walk = opt, opt_walk
        self.sample, self.trace = sample, trace
        self.checker = Checker(model.data())
        N = model.N
        self.long = set()
        if arm.uncertified:
            for i in range(N):
                row = sorted(model.D[i][j] for j in range(N) if j != i)
                cut = row[(len(row) * LONG[0]) // LONG[1]]
                self.long |= {(i, j) for j in range(N) if j != i and model.D[i][j] > cut}
        self.memo = {}
        self.good = []                       # [length, walk, arcs] of the best recorded tours (G13)
        self.uses, self.fails = {}, {}       # G12 counts per arc
        self.incumbent = None                # (U, walk)
        self.last_gain = 0
        self.saturated, self.saturated_at = False, None
        self.ops = self.evals = self.attempts = self.feasible = self.decisions = 0
        self.agent_draws = 0
        self.excl = {u: 0 for u in units.ORDER + ("A5",)}
        self.invalid, self.first_invalid = 0, None
        self.counterexamples = []
        self.curve, self.snapshots, self.next_snapshot = [], [], 0
        self.targets = {"first": None, "gap10": None, "gap5": None, "optimum": None}
        self.samples = []
        self.diag = {"sampled": 0, "ys_num": 0, "ys_den": 0, "changed": {}, "reproduced": 0}

    # --- units ------------------------------------------------------------------------------------

    def judge(self, prefix, length, t, c, mode="first"):
        """Certificates of the units in force against prefix + [c], and the uncertified exclusion."""
        certs = units.certificates(self.m, prefix, length, t, c, self.memo, self.incumbent, mode,
                                   enabled=self.arm.units)
        long = self.arm.uncertified and (prefix[-1], c) in self.long
        return certs, long

    def weight(self, i, j, use_g13=True, use_g12=True):
        w = fractions.Fraction(1)
        if self.arm.empirical and use_g13 and self.good:
            s = sum(1 for g in self.good if (i, j) in g[2])
            if not self.arm.thresholds or s >= SUPPORT_G13:
                w *= fractions.Fraction(len(self.good) + BETA * s, len(self.good))
        u, f = self.uses.get((i, j), 0), self.fails.get((i, j), 0)
        if self.arm.empirical and use_g12 and u:
            if not self.arm.thresholds or (u >= USES_G12 and f * RATE_G12[1] >= RATE_G12[0] * u):
                w /= fractions.Fraction(u + GAMMA * f, u)
        return w

    def weights(self, last, cands, use_g13=True, use_g12=True):
        return integer_weights([self.weight(last, c, use_g13, use_g12) for c in cands])

    # --- one decision ---------------------------------------------------------------------------

    def decide(self, prefix, length, t, on_opt):
        """Judge every unvisited city; return the chosen city or None (no open city or budget)."""
        self.decisions += 1
        dec = self.decisions
        last = prefix[-1]
        seen = set(prefix)
        rest = [c for c in range(self.m.N) if c not in seen]
        if self.arm.draws_only:
            k = 0
            while self.ops < self.budget:
                self.ops += 1
                c = rest[rng.uniform_index(rng.draw(self.seed, "construct", 0, dec, k), len(rest))]
                k += 1
                if not any(self.m.must[p][c] and p not in seen for p in range(self.m.N)):
                    return c
            return None
        opened = []
        for c in rest:
            if self.ops >= self.budget:
                return None
            self.ops += 1
            certs, long = self.judge(prefix, length, t, c)
            if certs:
                cert = certs[0]
                self.excl[cert["unit"]] += 1
                ok, why = self.checker.check(cert)
                if not ok:
                    self.invalid += 1
                    if self.first_invalid is None:
                        self.first_invalid = {"unit": cert["unit"], "prefix": list(prefix), "ext": c,
                                              "premise": cert["evidence"], "reason": why}
                if on_opt and self.opt_walk and c == self.opt_walk[len(prefix)] and len(self.counterexamples) < 20:
                    self.counterexamples.append({"unit": cert["unit"], "prefix": list(prefix), "ext": c,
                                                 "valid": ok})
                continue
            if long:
                self.excl["A5"] += 1
                if on_opt and self.opt_walk and c == self.opt_walk[len(prefix)] and len(self.counterexamples) < 20:
                    self.counterexamples.append({"unit": "A5", "prefix": list(prefix), "ext": c, "valid": False})
                continue
            opened.append(c)
        r = rng.draw(self.seed, "construct", 0, dec)
        choice = None
        if opened:
            w = self.weights(last, opened) if self.arm.empirical else [1] * len(opened)
            choice = opened[rng.choose(r, w)]
        if self.sample and self.sampled(dec):
            self.diagnose(dec, prefix, length, t, rest, opened, choice, r)
        return choice

    # --- sampling and interventions (C6, C7) -------------------------------------------------------

    def sampled(self, dec):
        block, offset = divmod(dec - 1, BLOCK)
        return offset == rng.uniform_index(rng.draw(self.seed, "sample", 0, block), BLOCK)

    def diagnose(self, dec, prefix, length, t, rest, opened, choice, r):
        last = prefix[-1]
        applies = {}
        for c in rest:
            certs, long = self.judge(prefix, length, t, c, mode="all")
            applies[c] = {x["unit"] for x in certs} | ({"A5"} if long else set())
        full_open = [c for c in rest if not applies[c]]
        reproduced = full_open == opened
        self.diag["sampled"] += 1
        self.diag["reproduced"] += int(reproduced)
        excluded = [c for c in rest if applies[c]]
        only_windows = [c for c in excluded if applies[c] <= set(WINDOWS)]
        self.diag["ys_num"] += len(only_windows)
        self.diag["ys_den"] += len(rest)

        def outcome(open_set, use_g13=True, use_g12=True, uniform=False):
            if not open_set:
                return None, None
            if self.arm.empirical and not uniform:
                w = self.weights(last, open_set, use_g13, use_g12)
            else:
                w = [1] * len(open_set)
            return open_set[rng.choose(r, w)], w

        actual_w = outcome(opened)[1]
        record = {"decision": dec, "prefix_len": len(prefix), "open": opened, "choice": choice,
                  "reproduced": reproduced, "interventions": {}}
        classes = {k: v for k, v in CLASSES.items() if set(v) & set(self.arm.units)}
        for name, removed in classes.items():
            new_open = [c for c in rest if not (applies[c] - set(removed))]
            ch, w = outcome(new_open)
            refused = ch is not None and bool(applies.get(ch))
            record["interventions"][name] = self._effect(opened, new_open, actual_w, w, choice, ch, refused)
        if self.arm.empirical:
            for name, kw in (("empirical", {"uniform": True}), ("G12", {"use_g12": False}),
                             ("G13", {"use_g13": False})):
                ch, w = outcome(opened, **kw)
                record["interventions"][name] = self._effect(opened, opened, actual_w, w, choice, ch, False)
        for name, eff in record["interventions"].items():
            agg = self.diag["changed"].setdefault(name, {"set": 0, "distribution": 0, "city": 0,
                                                         "forced_end": 0, "refused": 0})
            for k in agg:
                agg[k] += int(eff[k])
        if self.trace is not None:
            self.trace.write(json.dumps(record) + "\n")

    @staticmethod
    def _effect(opened, new_open, w0, w1, c0, c1, refused):
        return {"set": new_open != opened,
                "distribution": new_open != opened or w0 != w1,
                "city": c0 != c1,
                "forced_end": (c0 is None) != (c1 is None),
                "refused": refused}

    # --- attempts ---------------------------------------------------------------------------------

    def count(self, taken, failed):
        if not self.arm.empirical:
            return
        for a in taken:
            self.uses[a] = self.uses.get(a, 0) + 1
        if failed and taken:
            self.fails[taken[-1]] = self.fails.get(taken[-1], 0) + 1

    def attempt(self):
        m = self.m
        D, A, B, N = m.D, m.A, m.B, m.N
        prefix, length, t = [0], 0, 0
        self.attempts += 1
        if self.arm.saturation and self.saturated and self.incumbent:
            k = self.agent_draws
            self.agent_draws += 1
            if rng.choose(rng.draw(self.seed, "agent", 0, k, 0), [1, 1]) == 0:
                r = N // 4 + rng.uniform_index(rng.draw(self.seed, "agent", 0, k, 1), (3 * N) // 4 - N // 4 + 1)
                for c in self.incumbent[1][1:r]:
                    length, t = length + D[prefix[-1]][c], max(t + D[prefix[-1]][c], A[c])
                    prefix.append(c)
        taken = []
        while len(prefix) < N:
            on_opt = bool(self.opt_walk) and prefix == self.opt_walk[:len(prefix)]
            c = self.decide(prefix, length, t, on_opt)
            if c is None:
                self.count(taken, True)
                return None
            self.evals += 1
            taken.append((prefix[-1], c))
            length, t = length + D[prefix[-1]][c], max(t + D[prefix[-1]][c], A[c])
            prefix.append(c)
            if t > B[c]:
                self.count(taken, True)
                return None
            if "G6" in self.arm.units:
                units.remember(self.memo, prefix, length, t)
        t = max(t + D[prefix[-1]][0], A[0])
        if t > B[0]:
            self.count(taken, True)
            return None
        self.count(taken, False)
        return prefix, length + D[prefix[-1]][0]

    def record(self, walk, length):
        self.feasible += 1
        if self.targets["first"] is None:
            self.targets["first"] = self.ops
        if self.arm.empirical:
            arcs = {(walk[i], walk[(i + 1) % len(walk)]) for i in range(len(walk))}
            if not any(g[1] == walk for g in self.good):
                self.good = sorted(self.good + [[length, walk, arcs]], key=lambda g: g[0])[:GOOD]
        if self.incumbent is None or length < self.incumbent[0]:
            self.incumbent = (length, list(walk))
            self.last_gain = self.evals
            self.curve.append([self.ops, length])
            if self.opt:
                gap = length - self.opt
                if self.targets["gap10"] is None and gap * 10 <= self.opt:
                    self.targets["gap10"] = self.ops
                if self.targets["gap5"] is None and gap * 20 <= self.opt:
                    self.targets["gap5"] = self.ops
                if self.targets["optimum"] is None and gap == 0:
                    self.targets["optimum"] = self.ops

    def snapshot(self):
        while self.ops >= self.next_snapshot:
            self.snapshots.append({"ops": self.next_snapshot, "evals": self.evals,
                                   "incumbent": self.incumbent[0] if self.incumbent else None,
                                   "memo": sum(len(v) for v in self.memo.values()),
                                   "good": len(self.good), "arcs_g12": len(self.fails),
                                   "saturated": self.saturated})
            self.next_snapshot += SNAPSHOT

    def run(self):
        while self.ops < self.budget:
            got = self.attempt()
            if got:
                self.record(*got)
                if self.opt is not None and got[1] == self.opt:
                    self.snapshot()
                    break
            if self.arm.saturation and not self.saturated and self.evals - self.last_gain > SATURATION:
                self.saturated, self.saturated_at = True, self.ops
            self.snapshot()
        return self.result()

    def result(self):
        return {"arm": self.arm.name, "seed": self.seed, "budget": self.budget, "ops": self.ops,
                "evals": self.evals, "attempts": self.attempts, "decisions": self.decisions,
                "feasible": self.feasible, "best": self.incumbent[0] if self.incumbent else None,
                "best_walk": self.incumbent[1] if self.incumbent else None,
                "optimum": self.opt, "targets": self.targets, "curve": self.curve,
                "exclusions": self.excl, "checks": self.checker.checked, "invalid": self.invalid,
                "first_invalid": self.first_invalid, "counterexamples": self.counterexamples,
                "saturated_at": self.saturated_at, "snapshots": self.snapshots, "diagnostics": self.diag}
