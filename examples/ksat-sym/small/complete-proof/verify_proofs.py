"""Check complete-proof/results.json on any platform, without counting instructions again.

measure.py --check recounts the executed CPython instructions, so it needs the exact interpreter
build of metarule-transfer/freeze.json. This script checks everything else, on any CPython 3.12
or later:

  * every archive the measurement reads matches its SHA-256 in metarule-transfer/reproduction.json;
  * the independent checker accepts each of the 24 archived proofs as a complete UNSAT refutation,
    with the report saved in the trace, and both arms of a target give the same proof;
  * the proof digest, empty clause, events and DAG nodes saved for each pair are those of the archive;
  * the archived costs in results.json are those of the archives, and the sums that combine them
    with the saved checker counts hold, as do the paired differences and the medians of each group.

    python -B examples/ksat-sym/small/complete-proof/verify_proofs.py

The counts of executed instructions themselves (independent_check) are taken from results.json:
only measure.py on the frozen interpreter recounts them.
"""
import gzip
import hashlib
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
META = SMALL / "metarule-transfer"
sys.path.insert(0, str(SMALL / "recognizer-comparison"))
from verify_results import CHECK  # noqa: E402  the frozen independent checker

ARMS = ("given_both", "learn_both")


def load_input(target):
    """The frozen target formula, by the same path as measure.py."""
    size = int(target[1])
    data = json.loads((SMALL / "inputs" / f"p{size + 1}-{target}.json").read_bytes())
    return data


def check_pair(arm, source, target, saved, expected):
    key = f"{source}_to_{target}"

    def archive(name):
        relative = f"{arm}/{key}{name}"
        data = (META / "results" / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected[relative]:
            raise ValueError(f"archive mismatch in {relative}")
        return json.loads(gzip.decompress(data) if name.endswith(".gz") else data)

    result, trace, transfer = archive(".json"), archive("-solver.json.gz"), archive("-target.json.gz")
    formula = load_input(target)
    assert (result["arm"], result["source"], result["target"]) == (arm, source, target)
    report = CHECK(formula["clauses"], formula["nvars"], transfer["maps"], trace["events"])
    assert report == trace["check"] and report["verified"] and report["status"] == "UNSAT", key
    assert report["final_clause_id"] == trace["events"][-1]["empty"], key
    costs = result["work"]
    assert all(costs[k] == v for k, v in trace["work"].items()), key
    data = json.dumps([transfer["maps"], trace["events"]], sort_keys=True, separators=(",", ":")).encode()
    observed = {"proof_sha256": hashlib.sha256(data).hexdigest(), "empty_clause": report["final_clause_id"],
                "events": report["events_checked"], "final_dag_nodes": report["final_dag_nodes"],
                "source_prepared": costs["source_online"], "source_setup": costs["source_setup"],
                "target_setup": costs["target_setup"],
                "apply_and_admit": costs["application"] + costs["admission"],
                "solver_to_verdict": costs["solver_to_verdict"]}
    for k, v in observed.items():
        assert saved[k] == v, (key, arm, k, saved[k], v)
    checker = saved["independent_check"]
    tail = costs["solver_to_verdict"] - costs["solver_to_first_direct"]
    prepared = costs["source_online"] + costs["application"] + costs["admission"] + costs["solver_to_verdict"] + checker
    assert prepared == saved["pair_prepared"] == costs["pair_online"] + tail + checker, (key, arm)
    cold = prepared + costs["source_setup"] + costs["target_setup"]
    assert cold == saved["pair_cold"] == costs["pair_cold"] + tail + checker, (key, arm)


def main():
    saved = json.loads((HERE / "results.json").read_bytes())
    expected = json.loads((META / "reproduction.json").read_bytes())["sha256"]
    proofs = {}
    for row in saved["pairs"]:
        for arm in ARMS:
            check_pair(arm, row["source"], row["target"], row[arm], expected)
            obs = {k: row[arm][k] for k in ("proof_sha256", "empty_clause", "events", "final_dag_nodes",
                                            "solver_to_verdict", "independent_check")}
            assert proofs.setdefault(row["target"], obs) == obs, row["target"]
        given, learned = row["given_both"], row["learn_both"]
        assert given["target_setup"] == learned["target_setup"] and given["apply_and_admit"] == learned["apply_and_admit"]
        assert row["paired_extra"] == learned["pair_prepared"] - given["pair_prepared"]
        assert row["paired_extra"] == learned["source_prepared"] - given["source_prepared"]
        assert row["paired_extra_cold"] == learned["pair_cold"] - given["pair_cold"]
    assert proofs == saved["target_proofs"]
    for g in saved["groups"]:
        rows = [r for r in saved["pairs"] if r["source"].startswith(g["source"]) and r["target"].startswith(g["target"])]
        assert g["n"] == len(rows)
        assert g["median_given_prepared"] == statistics.median(r["given_both"]["pair_prepared"] for r in rows)
        assert g["median_learned_prepared"] == statistics.median(r["learn_both"]["pair_prepared"] for r in rows)
        assert g["median_paired_extra"] == statistics.median(r["paired_extra"] for r in rows)
        assert g["median_paired_extra_cold"] == statistics.median(r["paired_extra_cold"] for r in rows)
    n = len(saved["pairs"])
    print(f"Verified {2 * n} archived proofs and the saved costs of {n} paired transfers "
          f"(instruction counts as saved; recount with measure.py --check on the frozen interpreter).")


if __name__ == "__main__":
    main()
