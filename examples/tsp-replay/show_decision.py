"""Show one cooperative decision of a tsp-coop record and check it.

    python -B examples/tsp-replay/show_decision.py RR-1-2000 1851

Prints the ZTES event of the opening, recomputes the incumbent bound of each candidate with
neither, either and both fresh reports (the four-way test of Section 6.4), the choice the draw
makes in each world, and replays the record up to that event. docs/one-decision.md explains the
output.
"""
import gzip
import json
from pathlib import Path
import sys

from capture import inputs
from study import COOP, name

from ztes.substrate.replay import verify

HERE = Path(__file__).resolve().parent


def bounds(row, rows, d, hidden):
    """G7 bound of each candidate: cost to it plus the best known incoming arc of every city left.
    A city's report counts unless it is hidden, in which case its static minimum counts instead."""
    n, size = row["n"], len(d)
    low = {j: min(d[i][j] for i in range(size) if i != j) for j in range(size)}
    published = {}
    for r in rows[:n]:
        if r["mask"] == row["mask"]:                 # only the same visited set can publish a term
            for j, entries in r["reports"]:
                for c, value in entries:
                    published[c, j] = (value, r["n"])
    p = row["prefix"]
    rest = [j for j in range(size) if j not in p]
    out = {}
    for c in row["before"]:
        total = row["length"] + d[p[-1]][c]
        for j in rest + [0]:
            if j != c:
                value, at = published.get((c, j), (low[j], 0))
                total += low[j] if (j in hidden and at == n) else value
        out[c] = total
    return out


def main(key, opening):
    case, = [c for c in COOP if name(c) == key]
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
    hidden_sets = [("neither report", [j for j, _ in row["fresh"]]),
                   (f"only {row['fresh'][0][0]}", [row["fresh"][1][0]]),
                   (f"only {row['fresh'][1][0]}", [row["fresh"][0][0]]),
                   ("both reports", [])]
    print(f"draw r = {row['draw']}  (index = r · |eligible| >> 64)")
    print(f"{'world':<16} " + " ".join(f"bound({c})" for c in row["before"]) + "   eligible   choice")
    for label, hidden in hidden_sets:
        b = bounds(row, rows, d, hidden)
        eligible = [c for c in row["before"] if b[c] < row["incumbent"][0]]
        choice = eligible[(row["draw"] * len(eligible)) >> 64] if eligible else None
        print(f"{label:<16} " + " ".join(f"{b[c]:>9}" for c in row["before"])
              + f"   {str(eligible):<10} {choice}")
    print(f"recorded choice {row['choice']}; joint change: {row['joint']}")
    errors = verify(events[:coord["n"] + 1])
    print("replay of the record through this event:", "OK" if not errors else errors[:2])


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
