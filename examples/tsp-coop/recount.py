"""Compare the historical city mask with the corrected publication mask on the same decisions.

Run from any directory with Python 3.12+: python recount.py --workers 4 --out recount.jsonl
The main series (seeds 1–38) and the second pilot (904–906) use the original inputs and budget.
Each output row retains every opening positive under either intervention. Opening IDs are local to
an arm and seed, so identical totals cannot hide a lost opening compensated by a newly found one.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from protocol import rng, tsp_coop, tsp_coop_engine, tsp_units


class Recount(tsp_coop_engine.CoopRun):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.positive_openings = []

    def fresh_reports(self, prefix, cands, k):
        fresh = super().fresh_reports(prefix, cands, k)
        cities = sorted({city for city, opening in fresh})
        self.legacy_positive = False
        if len(cities) < 2:
            return fresh

        # Historical world masks every visible term of a city, whatever its publication time.
        length = self.state[k][1]
        bounds = {}
        increments = {}
        for c in cands:
            bounds[c] = self.bound(prefix, length, c)
            rest = tsp_coop.rest_after(self.m, prefix, c)
            for city in cities:
                if city in rest or city == 0:
                    entry = self.cache.get(self.key(prefix, c, city))
                    if entry is not None:
                        increments[c, city] = entry[0] - self.m.min_in[city]
        draw = rng.draw(self.seed, "construct", k, self.decisions[k])
        incumbent = self.incumbent[0]

        def world(mask):
            eligible = [c for c in cands if bounds[c] - sum(
                increments.get((c, city), 0) for city in mask) < incumbent]
            chosen = eligible[rng.uniform_index(draw, len(eligible))] if eligible else None
            return chosen, eligible

        full, eligible = world(())
        if full is not None:
            for a, b in combinations(cities, 2):
                neither, _ = world((a, b))
                if neither is None or neither in eligible:
                    continue
                if world((b,))[0] == neither == world((a,))[0]:
                    self.legacy_positive = True
                    break
        return fresh

    def decide(self, k):
        previous = self.joint
        chosen = super().decide(k)
        corrected = self.joint > previous
        if self.legacy_positive or corrected:
            self.positive_openings.append({
                "opening": self.openings, "constructor": k, "decision": self.decisions[k],
                "legacy": self.legacy_positive, "corrected": corrected,
            })
        return chosen


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def run(job):
    arm, seed, budget = job
    matrix = read("examples/vns-tw/system.json")["constants"]["D"]
    family = read("examples/tsp-zero/family.json")
    instance = next(i for i in family["instances"] if i["half_width"] == 750)
    tours = read("examples/tsp-coop/fixtures/p3_state.json")["state"]["earlier_feasible_tours"]
    start = next(t["walk"] for t in tours if t["id"] == "U3786")
    model = tsp_units.Model(matrix, instance["A"], instance["B"], family["PAIRS"])
    audit = Recount(model, arm, seed, budget, start, restarts=True)
    result = audit.run()
    events = audit.positive_openings
    assert sum(e["corrected"] for e in events) == result["joint_changes"]
    assert result["invalid"] == 0 and result["replays"] == result["reproduced"]
    return {**result, "legacy_joint": sum(e["legacy"] for e in events), "positive_openings": events}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    jobs = [(arm, seed, 50_000) for seed in [904, 905, 906, *range(1, 39)] for arm in ("RR", "PR")]
    with args.out.open("x", encoding="utf-8") as out, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(run, jobs):
            out.write(json.dumps(row, separators=(",", ":")) + "\n")
            out.flush()
            print(row["order"], row["seed"], row["legacy_joint"], row["joint_changes"], flush=True)


if __name__ == "__main__":
    main()
