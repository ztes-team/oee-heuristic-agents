"""Extend archived paired costs through the complete native UNSAT proof check.

Run with the metarule-transfer freeze's CPython build and assertions enabled:
    python -B measure.py
The parent prints JSON. Each of the 24 full proof checks has a fresh interpreter.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

SMALL = Path(__file__).resolve().parents[1]
META = SMALL / "metarule-transfer"
sys.path.insert(0, str(SMALL / "schema-transfer"))
from meter import CHECK, metered
from verify_results import load_frozen_input, verify_fingerprints

ARMS = ("given_both", "learn_both")
CASES = ("h3-s1", "h3-s2", "h4-s1", "h4-s2")


def measure_pair(arm, source, target):
    expected = json.loads((META / "reproduction.json").read_bytes())["sha256"]
    key = f"{source}_to_{target}"

    def archive(name):
        relative = f"{arm}/{key}{name}"
        data = (META / "results" / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected[relative]:
            raise ValueError(f"Archive mismatch in {relative}")
        return json.loads(gzip.decompress(data) if name.endswith(".gz") else data)

    result = archive(".json")
    trace = archive("-solver.json.gz")
    transfer = archive("-target.json.gz")
    size = int(target[1])
    input_path = SMALL / "inputs" / f"p{size + 1}-{target}.json"
    formula, sha = load_frozen_input(input_path)
    assert (result["arm"], result["source"], result["target"], result["target_sha256"]) == (arm, source, target, sha)
    report, checker = metered(CHECK, formula["clauses"], formula["nvars"], transfer["maps"], trace["events"])
    assert report == trace["check"] and report["verified"] and report["status"] == "UNSAT"
    assert report["final_clause_id"] == trace["events"][-1]["empty"]
    costs = result["work"]
    assert all(costs[k] == v for k, v in trace["work"].items())
    tail = costs["solver_to_verdict"] - costs["solver_to_first_direct"]
    prepared = costs["source_online"] + costs["application"] + costs["admission"] + costs["solver_to_verdict"] + checker
    assert prepared == costs["pair_online"] + tail + checker
    cold = prepared + costs["source_setup"] + costs["target_setup"]
    assert cold == costs["pair_cold"] + tail + checker
    data = json.dumps([transfer["maps"], trace["events"]], sort_keys=True, separators=(",", ":")).encode()
    return {
        "proof_sha256": hashlib.sha256(data).hexdigest(), "empty_clause": report["final_clause_id"],
        "events": report["events_checked"], "final_dag_nodes": report["final_dag_nodes"],
        "source_prepared": costs["source_online"], "source_setup": costs["source_setup"],
        "target_setup": costs["target_setup"], "apply_and_admit": costs["application"] + costs["admission"],
        "solver_to_verdict": costs["solver_to_verdict"], "independent_check": checker,
        "pair_prepared": prepared, "pair_cold": cold,
    }


def evaluate():
    verify_fingerprints()
    per_target = {}
    pairs = []
    for source in CASES:
        for target in CASES:
            if source == target:
                continue
            row = {"source": source, "target": target}
            for arm in ARMS:
                cmd = [sys.executable, "-B", __file__, arm, source, target]
                row[arm] = json.loads(subprocess.check_output(cmd, env={**os.environ, "PYTHONHASHSEED": "0"}))
                observation = {k: row[arm][k] for k in ("proof_sha256", "empty_clause", "events",
                               "final_dag_nodes", "solver_to_verdict", "independent_check")}
                assert per_target.setdefault(target, observation) == observation
            given, learned = (row[a] for a in ARMS)
            for k in ("target_setup", "apply_and_admit"):
                assert given[k] == learned[k]
            row["paired_extra"] = learned["pair_prepared"] - given["pair_prepared"]
            assert row["paired_extra"] == learned["source_prepared"] - given["source_prepared"]
            row["paired_extra_cold"] = learned["pair_cold"] - given["pair_cold"]
            pairs.append(row)
    groups = []
    for source_size in ("h3", "h4"):
        for target_size in ("h3", "h4"):
            group = [r for r in pairs if r["source"].startswith(source_size) and r["target"].startswith(target_size)]
            groups.append({
                "source": source_size, "target": target_size, "n": len(group),
                "median_given_prepared": statistics.median(r["given_both"]["pair_prepared"] for r in group),
                "median_learned_prepared": statistics.median(r["learn_both"]["pair_prepared"] for r in group),
                "median_paired_extra": statistics.median(r["paired_extra"] for r in group),
                "median_paired_percent_extra": statistics.median(100 * r["paired_extra"] / r["given_both"]["pair_prepared"] for r in group),
                "median_paired_extra_cold": statistics.median(r["paired_extra_cold"] for r in group),
            })
    return {"unit": "executed CPython instructions", "python": sys.version,
            "endpoint": "complete native refutation accepted by the independent check_run checker",
            "comparison": "learn or supply the same source grammar and filter; both arms derive vocabulary and schema",
            "cost_scope": "archived source, application, admission and full solver work plus fresh checker work; excludes file I/O, offline replay and diagnostic interventions",
            "groups": groups, "target_proofs": per_target, "pairs": pairs}


if __name__ == "__main__":
    if sys.version != json.loads((META / "freeze.json").read_bytes())["python"] or not __debug__:
        raise RuntimeError("Use the CPython build from metarule-transfer/freeze.json with assertions enabled")
    if len(sys.argv) == 1:
        print(json.dumps(evaluate(), indent=2))
    elif sys.argv[1:] == ["--check"]:
        saved = json.loads(Path(__file__).with_name("results.json").read_bytes())
        if evaluate() != saved:
            raise SystemExit("Recomputed proof costs differ from complete-proof/results.json")
        print("Verified 24 archived proofs and matched all results for 12 paired transfers.")
    else:
        print(json.dumps(measure_pair(*sys.argv[1:])))
