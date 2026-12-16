"""Show one cooperative decision of a tsp-coop record and check it.

    python -B examples/tsp-replay/show_decision.py RR-1-2000 1851

Reconstruct each four-way comparison for pairs of fresh reports from distinct cities.
Identify reports by city and publication opening, keeping all other evidence fixed.
Compare the results to the saved worlds and replay through the event. See docs/one-decision.md.
"""
import gzip
from itertools import combinations
import json
from pathlib import Path
import sys

from capture import inputs
from study import COOP, name

from ztes.substrate.replay import verify

HERE = Path(__file__).resolve().parent


def comparison(row, published, d, low):
    """Rebuild the worlds in archive order. Only pairs from distinct cities qualify.

    published maps (candidate, city) to (value, publication opening) at this
    visited set. The publication can precede the constructor's current turn.
    """
    pairs = [(a, b) for a, b in combinations(row["fresh"], 2) if a[0] != b[0]]
    if not pairs:
        if row["worlds"] or row["joint"]:
            raise ValueError("unexpected comparison without two reporting cities")
        return []
    p = row["prefix"]
    rest = [j for j in range(len(d)) if j not in p] + [0]
    worlds = []

    def evaluate(hidden):
        bounds = {}
        for c in row["before"]:
            total = row["length"] + d[p[-1]][c]
            for j in rest:
                if j != c:
                    value, at = published.get((c, j), (low[j], 0))
                    total += low[j] if [j, at] in hidden else value
            bounds[c] = total
        eligible = [c for c in row["before"] if bounds[c] < row["incumbent"][0]]
        choice = eligible[(row["draw"] * len(eligible)) >> 64] if eligible else None
        worlds.append([hidden, eligible, choice])
        return bounds, eligible, choice

    full = evaluate([])
    results = []
    joint = False
    for a, b in pairs:
        neither, only_a, only_b = evaluate([a, b]), evaluate([b]), evaluate([a])
        initial = neither[2]
        changed = (initial is not None and initial == only_a[2] == only_b[2]
                   and full[2] is not None and initial not in full[1])
        joint |= changed
        results.append((a, b, (neither, only_a, only_b, full)))
    if worlds != row["worlds"] or full[2] != row["choice"] or joint != row["joint"]:
        raise ValueError(f"opening {row['n']}: recomputed worlds disagree with the record")
    return results


def show_pairs(row, rows, d):
    low = [min(d[i][j] for i in range(len(d)) if i != j) for j in range(len(d))]
    published = {}
    for r in rows[:row["n"]]:
        if r["mask"] == row["mask"]:
            for city, entries in r["reports"]:
                for c, value in entries:
                    published[c, city] = (value, r["n"])
    results = comparison(row, published, d, low)
    if not results:
        print("No fresh pair from distinct cities at this opening.")
    for a, b, values in results:
        if len(results) > 1:
            print(f"pair (city, publication opening): {a} and {b}")
        labels = ("neither report", f"only {a[0]}", f"only {b[0]}", "both reports")
        print(f"{'world':<16} " + " ".join(f"bound({c})" for c in row["before"]) + "   eligible   choice")
        for label, (bounds, eligible, choice) in zip(labels, values, strict=True):
            print(f"{label:<16} " + " ".join(f"{bounds[c]:>9}" for c in row["before"])
                  + f"   {str(eligible):<10} {choice}")


def main(key, opening):
    case, = [c for c in COOP if name(c) == key]
    if not 1 <= opening <= case[2]:
        raise ValueError(f"opening must be in 1..{case[2]}")
    d = inputs(*case)["model"]["D"]
    with gzip.open(HERE / "records" / f"{key}.jsonl.gz", "rb") as f:
        events = [json.loads(line) for line in f]
    rows = [e["payload"] for e in events[3:]]
    event = events[2 + opening]
    row = event["payload"]
    coord = event["coord"]
    print(f"record {key}: {len(events)} events; opening {opening} is event {coord['n']}")
    print(f"  ontology  {coord['ontology'][:12]}…  (event 2, decision/ontology.v1, proposes)")
    print(f"  criterion {coord['criterion'][:12]}…  (event 1, decision/criterion.v1, admits)")
    print(f"  prev      {coord['prev'][:12]}…  (address of event {coord['n'] - 1})")
    if case[0] == "P3":
        print("P3 control, recorded choices:", [world[-1] for world in row["worlds"]])
        check_replay(events, coord["n"])
        return
    print(f"constructor {row['k']}, its decision {row['decision']}, attempt {row['attempt']}")
    print(f"prefix of {len(row['prefix'])} cities, ending at {row['prefix'][-1]}: "
          f"length {row['length']}, service time {row['time']}")
    print(f"incumbent {row['incumbent'][0]}")
    print("cuts (city, unit, premise):")
    for c, unit, premise in row["cuts"]:
        print(f"  {c:>3} {unit:<4} {premise}")
    print(f"candidates after the rule checks: {row['before']}")
    print(f"reports published at this opening: {row['reports']}")
    print(f"fresh reports (city, opening): {row['fresh']}")
    print(f"draw r = {row['draw']}  (index = r · |eligible| >> 64)")
    show_pairs(row, rows, d)
    print(f"recorded choice {row['choice']}; joint change: {row['joint']}")
    check_replay(events, coord["n"])


def check_replay(events, n):
    errors = verify(events[:n + 1])
    if errors:
        raise ValueError(f"replay failed at or before event {n}: {errors[:2]}")
    print("replay of the record through this event: OK")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
