"""Check a comparison run against the frozen input, proof and first-use rule."""
import hashlib
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
ROOT = SMALL.parents[2]
CHECK = runpy.run_path(str(SMALL / "checker.py"))["check_run"]
ANALYZE = runpy.run_path(str(SMALL / "analyze.py"))


def read_json(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_frozen_input(path):
    """Check the actual input file against its original pre-run manifest."""
    name = path.relative_to(ROOT).as_posix()
    expected = read_json(SMALL / "FREEZE.json")["sha256"][name]
    raw = path.read_bytes()
    require(digest(raw) == expected, f"original input hash mismatch: {name}")
    return json.loads(raw), expected


def verify_trace(payload, permutations, events):
    """Check all inferences, then locate first direct use independently of the meter."""
    proof = CHECK(payload["clauses"], payload["nvars"], permutations, events)
    require(proof["status"] == "UNSAT", "expected a checked refutation")
    orbit_clauses = set()
    first = None
    for index, event in enumerate(events, 1):
        if event["type"] == "orbit":
            orbit_clauses.add(event["id"])
        elif event["type"] in ("propagate", "conflict") and event["clause"] in orbit_clauses:
            first = (index, event)
            break
    witness = proof["first_direct_use"]
    if first is None:
        require(witness is None, "checker found an earlier image use")
        return proof, None

    index, event = first
    require(witness is not None and witness["event_index"] == index and witness["event"] == event,
            "first directly used image differs from proof check")
    # Replay the clause scanner at the saved state, including admission order.
    # Removing a reason can change its ID while preserving the same unit literal.
    clauses, trail = ANALYZE["state_before"](payload["clauses"], events, index)
    action = ANALYZE["clause_action"](clauses, trail, payload["nvars"])
    require(action == event, "recorded event differs from the full next-action scan")
    without = ANALYZE["clause_action"](clauses, trail, payload["nvars"], omit=event["clause"])
    witness = dict(witness)
    witness["without_image"] = without
    witness["action_type_or_literal_changed"] = (
        (event["type"], event.get("lit")) != (without["type"], without.get("lit")))
    witness["in_final_proof"] = event["clause"] in proof["final_dag_orbit_ids"]
    return proof, witness


def verify_fingerprints():
    """Refuse changed frozen inputs or source code in either protocol."""
    for manifest, base in [(SMALL / "FREEZE.json", ROOT), (HERE / "freeze.json", SMALL)]:
        fingerprints = read_json(manifest)["sha256"]
        for filename, expected in fingerprints.items():
            raw = (base / filename).read_bytes()
            if "/inputs/" not in "/" + filename:
                raw = raw.replace(b"\r\n", b"\n")
            require(digest(raw) == expected, f"hash differs from {manifest.name}: {filename}")


def verify_counts(row, events, admissions, direct):
    work = row["work"]
    for k in ("recognition", "admission", "solver_to_verdict"):
        require(type(work[k]) is int and work[k] > 0, f"nonpositive {k}")
    first_orbit = work["solver_to_first_orbit"]
    if any(e["type"] == "orbit" for e in events):
        require(type(first_orbit) is int and 0 < first_orbit <= work["solver_to_verdict"],
                "invalid solver cost to first orbit")
    else:
        require(first_orbit is None, "work to an absent orbit")
    if direct is None:
        require(all(work[k] is None for k in
                    ("to_used_admission", "solver_to_first_direct", "total_to_first_direct")),
                "cost attached to an absent direct use")
        return
    prefix, setup = work["solver_to_first_direct"], work["to_used_admission"]
    full_setup = work["recognition"] + work["admission"]
    require(type(prefix) is int and first_orbit < prefix <= work["solver_to_verdict"],
            "invalid solver-prefix cost")
    require(type(setup) is int and work["recognition"] < setup <= full_setup,
            "invalid setup cost for the eventually used permutation")
    require(admissions[direct["perm_id"] - 1]["permutation"] == direct["permutation"],
            "wrong admission for the directly used image")
    require(work["total_to_first_direct"] == full_setup + prefix,
            "total omits or double-counts work to first direct use")


def verify_record(folder, holes, seed, arm):
    name = f"h{holes}-s{seed}-{arm}"
    row = read_json(folder / (name + ".json"))
    path = SMALL / "inputs" / f"p{holes + 1}-h{holes}-s{seed}.json"
    payload, sha = load_frozen_input(path)
    require((row["id"], row["arm"], row["input"], row["input_sha256"]) ==
            (name, arm, path.relative_to(SMALL).as_posix(), sha), name + ": identity")
    events, admissions = row["events"], row["admissions"]
    require(len(admissions) <= 12, name + ": witness cap exceeded")
    for number, admission in enumerate(admissions, 1):
        require(admission["id"] == number and admission["clauses_checked"] == len(payload["clauses"]),
                name + ": incomplete permutation admission")
    permutations = [a["permutation"] for a in admissions]
    require(len({tuple(p) for p in permutations}) == len(permutations),
            name + ": duplicate permutations")
    proof, direct = verify_trace(payload, permutations, events)
    require(row["check"] == proof and row["status"] == row["verdict"] == proof["status"]
            and row["empty"] == proof["final_clause_id"], name + ": proof summary")
    for counter, kind in [("decisions", "decide"), ("conflicts", "conflict"),
                          ("propagations", "propagate"), ("learned", "learn"),
                          ("orbit_clauses", "orbit")]:
        require(row[counter] == sum(e["type"] == kind for e in events), name + ": " + counter)
    if arm == "R":
        archive = read_json(SMALL / "results" / (name + ".json"))
        for key in ("input_sha256", "admissions", "recognizer", "events", "check"):
            require(row[key] == archive[key], name + ": differs from original R in " + key)
    verify_counts(row, events, admissions, direct)
    return row, direct


def main():
    if len(sys.argv) > 2:
        raise SystemExit("usage: python -B verify_results.py [results_dir]")
    folder = Path(sys.argv[1]) if len(sys.argv) == 2 else HERE / "results"
    verify_fingerprints()
    expected = {f"h{h}-s{s}-{a}.json" for h in (3, 4) for s in (1, 2) for a in ("R", "S")}
    require({p.name for p in folder.glob("h*-s*-*.json")} == expected,
            "expected precisely the eight paired comparison records")
    checked = {}
    for h in (3, 4):
        for s in (1, 2):
            pair = {}
            for arm in ("R", "S"):
                row, direct = verify_record(folder, h, s, arm)
                pair[arm] = {"input_sha256": row["input_sha256"],
                             "total_to_first_direct": row["work"]["total_to_first_direct"],
                             "first_direct": direct}
            require(pair["R"]["input_sha256"] == pair["S"]["input_sha256"], "unmatched inputs")
            costs = [pair[arm]["total_to_first_direct"] for arm in ("R", "S")]
            pair["R_minus_S_to_first_direct"] = None if None in costs else costs[0] - costs[1]
            checked[f"h{h}-s{s}"] = pair
    print(json.dumps(checked, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
