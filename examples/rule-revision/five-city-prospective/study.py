"""Run the frozen prospective comparison in four ordered stages, using only the standard library."""
from datetime import datetime, timezone
import hashlib
from itertools import permutations
import json
from pathlib import Path
import secrets
import sys

from gates import decide, metrics, paired

ROOT = Path(__file__).resolve().parent
CITIES = "0ABCDE"
PHASES = ("development", "validation", "test")
RULES = ("P1", "P2")
SOURCES = ("PROTOKOL.txt", "study.py", "gates.py", "audit.py")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checksum(name):
    return digest((ROOT / name).read_bytes())


def read(name):
    return json.loads((ROOT / name).read_bytes())


def save(name, value):
    data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    path = ROOT / name
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Existing artifact differs: {name}")
    else:
        with path.open("xb") as out:
            out.write(data)


def utc():
    return datetime.now(timezone.utc).isoformat()


def freeze():
    keys = {s: checksum(s) for s in SOURCES}
    if not (ROOT / "freeze.json").exists():
        save("freeze.json", {"utc": utc(), "files": keys})
    if read("freeze.json")["files"] != keys:
        raise ValueError("A committed source changed")


def hashed(seed, index, name):
    return hashlib.sha256(f"{seed}|{index}|{name}".encode("ascii")).digest()


def instance(seed, index):
    def draw(name, n):
        return int.from_bytes(hashed(seed, index, name)[:8], "big") % n
    return {
        "seed": seed, "index": index, "cities": CITIES,
        "matrix": [[0 if u == v else 2 + draw(f"edge:{u}:{v}", 8) for v in CITIES] for u in CITIES],
        "deadlines": {city: base + draw("due:" + city, 7) for city, base in zip(CITIES[1:], (23,24,26,37,40))}}


def state(case, route):
    path = "0" + route + "0"
    times = [case["matrix"][CITIES.index(u)][CITIES.index(v)] for u, v in zip(path, path[1:])]
    rows, clock = [], 0
    for i, city in enumerate(route):
        clock += times[i]
        rows.append((case["deadlines"][city] - clock, city, i))
    slack, anchor, i = min(rows)
    return {"length": sum(times), "anchor": anchor, "index": i, "slack": slack,
            "incoming": times[i], "outgoing": times[i+1], "late": [c for s,c,_ in rows if s < 0]}


def moves(s):
    right = s["incoming"] > s["outgoing"]
    return {"P1": "RIGHT" if right else "LEFT", "P2": "RIGHT" if right and s["slack"] > 0 else "LEFT"}


def choose_case(seed):
    rejected = []
    for index in range(10000):
        case = instance(seed, index)
        eligible, distinct = [], []
        feasible = 0
        for order in permutations(CITIES[1:]):
            tour = "".join(order)
            s = state(case, tour)
            if s["late"]:
                continue
            feasible += 1
            if s["index"] in (0, 4):
                continue
            eligible.append(tour)
            if moves(s)["P1"] != moves(s)["P2"]:
                distinct.append(tour)
        fresh_cost = any(c in (3, 6, 7) for row in case["matrix"] for c in row)
        counts = {"index": index, "feasible": feasible, "eligible": len(eligible),
                  "different_proposed_directions": len(distinct), "new_cost_present": fresh_cost}
        if len(eligible) < 46 or len(distinct) < 3 or not fresh_cost:
            rejected.append(counts)
            continue
        def by_tag(tours, tag):
            return sorted(tours, key=lambda t: (hashed(seed, index, tag + ":" + t), t))
        reserved = by_tag(distinct, "reserve")[:3]
        rest = by_tag(set(eligible).difference(reserved), "fill")
        split = {"development": [reserved[0]] + rest[:5], "validation": [reserved[1]] + rest[5:14],
                 "test": [reserved[2]] + rest[14:43], "unused": rest[43:]}
        assert [len(split[k]) for k in PHASES] == [6, 10, 30]
        assert len(set(t for k in PHASES for t in split[k])) == 46
        return case, split, {"selected": counts, "earlier_structural_counts": rejected}
    raise ValueError("Capacity criteria not met within the committed limit")


def plan():
    if not (ROOT / "seed.json").exists():
        save("seed.json", {"utc": utc(), "seed": secrets.token_hex(16), "freeze_sha256": checksum("freeze.json")})
    seed = read("seed.json")
    assert seed["freeze_sha256"] == checksum("freeze.json")
    case, split, selection = choose_case(seed["seed"])
    save("instance.json", case)
    save("split.json", split)
    save("selection.json", selection)


def score(case, tours):
    rows = []
    for tour in tours:
        s = state(case, tour)
        assert not s["late"] and 0 < s["index"] < 4
        actions = moves(s)
        attempts = {}
        for direction in sorted(set(actions.values())):
            i = s["index"]
            j = i + (1 if direction == "RIGHT" else -1)
            permutation = list(tour)
            permutation[i], permutation[j] = permutation[j], permutation[i]
            candidate = "".join(permutation)
            after = state(case, candidate)
            accepted = not after["late"] and after["length"] < s["length"]
            kept_length = after["length"] if accepted else s["length"]
            attempts[direction] = {
                "move": direction, "candidate": candidate, "candidate_length": after["length"],
                "feasible": not after["late"], "violated_windows": after["late"], "accepted": accepted,
                "after": candidate if accepted else tour, "after_length": kept_length, "gain": s["length"]-kept_length}
        rows.append({"tour": tour, "initial_length": s["length"], "before": s,
                     "policies": {p: attempts[actions[p]] for p in RULES}})
    return rows


def inputs():
    return {s: checksum(s) for s in ("freeze.json", "seed.json", "instance.json", "split.json", "selection.json")}


def select():
    case, split = read("instance.json"), read("split.json")
    rows = {k: score(case, split[k]) for k in ("development", "validation")}
    measures = {k: {p: metrics(rs, p) for p in RULES} for k, rs in rows.items()}
    save("selection-rows.json", rows)
    save("decision.json", {**measures, "gates": decide(measures["development"], measures["validation"]),
                           "input_hashes": inputs(), "selection_rows_sha256": checksum("selection-rows.json")})


def test():
    decision = read("decision.json")
    assert decision["input_hashes"] == inputs()
    assert decision["selection_rows_sha256"] == checksum("selection-rows.json")
    choices = decision["gates"]
    assert choices == decide(decision["development"], decision["validation"])
    rows = score(read("instance.json"), read("split.json")["test"])
    measures = {p: metrics(rows, p) for p in RULES}
    result = {"decision_sha256": checksum("decision.json"), "policies": measures,
              "active": {k: measures[choices[k]] for k in ("strict", "tiebreak")},
              "paired_active": paired(rows, choices["strict"], choices["tiebreak"]),
              "paired_candidates": paired(rows, "P1", "P2"), "rows": rows}
    save("test.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("freeze","plan","select","test"):
        raise SystemExit("Use: study.py {freeze|plan|select|test}")
    mode = sys.argv[1]
    if mode != "freeze" and not (ROOT / "freeze.json").is_file():
        raise SystemExit("Freeze protocol and code first")
    freeze()
    if mode != "freeze":
        {"plan": plan, "select": select, "test": test}[mode]()
    else:
        print(checksum("freeze.json"))
