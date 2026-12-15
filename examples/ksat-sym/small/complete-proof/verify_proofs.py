"""Check complete-proof/results.json on any platform, without counting instructions again.

measure.py --check recounts the executed CPython instructions, so it needs the exact interpreter
build of metarule-transfer/freeze.json. This script checks everything else, on any CPython 3.12
or later:

  * all 12 ordered pairs and all four size groups occur once, with their paired percent medians;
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
from collections import Counter
from itertools import permutations, product
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
META = SMALL / "metarule-transfer"
sys.path.insert(0, str(SMALL / "recognizer-comparison"))
from verify_results import CHECK, load_frozen_input, require  # noqa: E402

ARMS = ("given_both", "learn_both")
CASES = ("h3-s1", "h3-s2", "h4-s1", "h4-s2")  # fixed by measure.py


def check_coverage(rows, expected, label):
    """A repeated row cannot replace a missing one, even if all medians stay the same."""
    counts = Counter((row["source"], row["target"]) for row in rows)
    required = Counter(expected)
    require(counts == required, f"{label}: missing {required - counts}, unexpected {counts - required}")


def check_pair(arm, source, target, saved, expected, inputs):
    key = f"{source}_to_{target}"

    def archive(name):
        relative = f"{arm}/{key}{name}"
        data = (META / "results" / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected[relative]:
            raise ValueError(f"archive mismatch in {relative}")
        return json.loads(gzip.decompress(data) if name.endswith(".gz") else data)

    result, trace, transfer = archive(".json"), archive("-solver.json.gz"), archive("-target.json.gz")
    formula, digest = inputs[target]
    require((result["arm"], result["source"], result["target"]) == (arm, source, target),
            f"{key} {arm}: archive identity")
    require(result["target_sha256"] == digest and result["source_sha256"] == inputs[source][1],
            f"{key} {arm}: input hashes")
    report = CHECK(formula["clauses"], formula["nvars"], transfer["maps"], trace["events"])
    require(report == trace["check"] and report["verified"] and report["status"] == "UNSAT",
            f"{key} {arm}: proof report")
    require(report["final_clause_id"] == trace["events"][-1]["empty"], f"{key} {arm}: empty clause")
    costs = result["work"]
    require(all(costs[k] == v for k, v in trace["work"].items()), f"{key} {arm}: archived work")
    data = json.dumps([transfer["maps"], trace["events"]], sort_keys=True, separators=(",", ":")).encode()
    observed = {"proof_sha256": hashlib.sha256(data).hexdigest(), "empty_clause": report["final_clause_id"],
                "events": report["events_checked"], "final_dag_nodes": report["final_dag_nodes"],
                "source_prepared": costs["source_online"], "source_setup": costs["source_setup"],
                "target_setup": costs["target_setup"],
                "apply_and_admit": costs["application"] + costs["admission"],
                "solver_to_verdict": costs["solver_to_verdict"]}
    for k, v in observed.items():
        require(type(saved[k]) is type(v) and saved[k] == v, f"{key} {arm}: {k} differs from archive")
    checker = saved["independent_check"]
    require(type(checker) is int and checker > 0, f"{key} {arm}: invalid independent_check")
    tail = costs["solver_to_verdict"] - costs["solver_to_first_direct"]
    prepared = costs["source_online"] + costs["application"] + costs["admission"] + costs["solver_to_verdict"] + checker
    require(prepared == saved["pair_prepared"] == costs["pair_online"] + tail + checker,
            f"{key} {arm}: prepared total")
    cold = prepared + costs["source_setup"] + costs["target_setup"]
    require(cold == saved["pair_cold"] == costs["pair_cold"] + tail + checker, f"{key} {arm}: cold total")


def verify(saved):
    """Validate a portable report. Every check must also run under python -O."""
    check_coverage(saved["pairs"], permutations(CASES, 2), "pairs")
    check_coverage(saved["groups"], product(("h3", "h4"), repeat=2), "groups")
    freeze = json.loads((META / "freeze.json").read_bytes())
    require(saved["python"] == freeze["python"] and saved["unit"] == "executed CPython instructions",
            "unexpected interpreter or cost unit")
    inputs = {case: load_frozen_input(SMALL / "inputs" / f"p{int(case[1])+1}-{case}.json")
              for case in CASES}
    for case, (_, digest) in inputs.items():
        require(digest == freeze["sha256"][f"inputs/p{int(case[1])+1}-{case}.json"],
                f"{case}: transfer input differs from original input")
    expected = json.loads((META / "reproduction.json").read_bytes())["sha256"]
    proofs = {}
    for row in saved["pairs"]:
        source, target = row["source"], row["target"]
        key = f"{source}_to_{target}"
        for arm in ARMS:
            check_pair(arm, source, target, row[arm], expected, inputs)
            obs = {k: row[arm][k] for k in ("proof_sha256", "empty_clause", "events", "final_dag_nodes",
                                            "solver_to_verdict", "independent_check")}
            require(proofs.setdefault(target, obs) == obs, f"{target}: inconsistent proof")
        given, learned = row["given_both"], row["learn_both"]
        for field in ("target_setup", "apply_and_admit"):
            require(given[field] == learned[field], f"{key}: inconsistent {field}")
        require(row["paired_extra"] == learned["pair_prepared"] - given["pair_prepared"]
                == learned["source_prepared"] - given["source_prepared"], f"{key}: paired_extra")
        require(row["paired_extra_cold"] == learned["pair_cold"] - given["pair_cold"],
                f"{key}: paired_extra_cold")
    require(proofs == saved["target_proofs"], "target_proofs differ from the checked proofs")
    for group in saved["groups"]:
        source, target = group["source"], group["target"]
        rows = [r for r in saved["pairs"] if r["source"].startswith(source) and r["target"].startswith(target)]
        values = {
            "n": len(rows),
            "median_given_prepared": statistics.median(r["given_both"]["pair_prepared"] for r in rows),
            "median_learned_prepared": statistics.median(r["learn_both"]["pair_prepared"] for r in rows),
            "median_paired_extra": statistics.median(r["paired_extra"] for r in rows),
            "median_paired_percent_extra": statistics.median(
                100 * r["paired_extra"] / r["given_both"]["pair_prepared"] for r in rows),
            "median_paired_extra_cold": statistics.median(r["paired_extra_cold"] for r in rows),
        }
        for field, value in values.items():
            require(group[field] == value, f"{source} to {target}: inconsistent {field}")


def main():
    saved = json.loads((HERE / "results.json").read_bytes())
    verify(saved)
    n = len(saved["pairs"])
    print(f"Verified {2 * n} archived proofs and the saved costs of {n} paired transfers "
          f"(instruction counts as saved; recount with measure.py --check on the frozen interpreter).")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, IndexError) as error:
        raise SystemExit(f"Verification failed: {error}") from error
