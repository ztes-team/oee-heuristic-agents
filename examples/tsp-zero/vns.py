"""The reference of tsp-zero (DESIGN.md §5): VNS with predefined knowledge, natively, at the same
budget of evaluations as the agents. Not executed by ZTES.

It uses the neighborhood, the value and the statuses of vns-tw (its lib.py): the segment exchange
N1 with its 9,139 moves, the lexicographic value (precedence pairs violated, lateness, length) and
the start in the order in which the windows close. One searcher: shake the incumbent by k recorded
draws, descend by best improvement, move or widen k up to KMAX = 3. As in ontology v3 of vns-tw, a
descent does not take a move to a tour already recorded while another improving move would do.
An evaluation is one move whose value is judged.

    python examples/tsp-zero/vns.py --seed 1 --budget 1000000 --width 750
"""
import argparse
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
TW = {}
exec((HERE.parent / "vns-tw" / "lib.py").read_text(encoding="utf8"), TW)
import importlib.util
spec = importlib.util.spec_from_file_location("proto", HERE / "prototype.py")
proto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proto)
KMAX = 3


class VNS:
    def __init__(self, seed, D, A, B, PAIRS, N):
        self.D, self.A, self.B, self.PAIRS, self.N = D, A, B, PAIRS, N
        self.MOVES = TW["segment_moves"](N)
        self.rng = random.Random(seed)
        self.evals = 0
        self.seen = set()
        self.curve, self.first_feasible = [], None

    def val(self, walk):
        st = TW["state"](self.D, self.A, self.B, self.PAIRS, [], walk)
        return st, TW["value"](st, 0)

    def descend(self, walk, budget):
        st, v = self.val(walk)
        while self.evals < budget:
            best = fresh = None
            for m in range(len(self.MOVES)):
                if self.evals >= budget:
                    break
                self.evals += 1
                if TW["lowers"](self.D, self.A, self.B, self.PAIRS, [], 0, self.MOVES, walk, st, m, v):
                    va = TW["value_after"](self.D, self.A, self.B, self.PAIRS, [], 0, self.MOVES, walk, st, m)
                    if best is None or va < best[0]:
                        best = (va, m)
                    if tuple(TW["exchange"](self.MOVES, walk, m)) not in self.seen and (fresh is None or va < fresh[0]):
                        fresh = (va, m)
            pick = fresh or best
            if pick is None:
                return walk, v                      # a local optimum
            walk = TW["exchange"](self.MOVES, walk, pick[1])
            st, v = self.val(walk)
        return walk, v

    def run(self, budget, opt):
        inc, iv = self.descend(TW["by_closing"](self.B, self.N), budget)
        self.note(iv)
        k = 1
        while self.evals < budget:
            self.seen.add(tuple(inc))
            shaken = inc
            for step in range(k):
                shaken = TW["exchange"](self.MOVES, shaken, self.rng.randrange(len(self.MOVES)))
            self.seen.add(tuple(shaken))
            w, v = self.descend(shaken, budget)
            if v < iv:
                inc, iv, k = w, v, 1
                self.note(iv)
                if iv[:3] == [0, 0, 0] and iv[3] == opt:
                    break
            else:
                k = k % KMAX + 1
        self.best, self.value = inc, iv
        return self

    def note(self, v):
        if v[:3] == [0, 0, 0]:
            if self.first_feasible is None:
                self.first_feasible = self.evals
            self.curve.append([self.evals, v[3]])


def run(seed, budget, width=750):
    D, A, B, PAIRS, N, opt, opt_walk = proto.load(width)
    r = VNS(seed, D, A, B, PAIRS, N).run(budget, opt)
    feasible = r.value[:3] == [0, 0, 0]
    best = r.value[3] if feasible else None
    return {"variant": "VNS", "k": 1, "seed": seed, "width": width, "budget": budget, "evals": r.evals,
            "first_feasible": r.first_feasible, "best": best, "optimum": opt,
            "gap_permille": None if best is None or not opt else (best - opt) * 1000 // opt, "curve": r.curve}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--budget", type=int, default=100000)
    ap.add_argument("--width", default="750")
    a = ap.parse_args()
    print(json.dumps(run(a.seed, a.budget, None if a.width == "none" else int(a.width))))
