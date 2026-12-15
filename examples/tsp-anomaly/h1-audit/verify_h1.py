"""Audit saved tsp-anomaly exclusions. Reads JSONL records and frozen tours only."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from audit_io import frozen_bytes, run

EXPECTED_BYTES = 165_162_539
EXPECTED_SHA256 = "6bd43f3d22866424d906f5ca5d477ace28ede5ddf2332d598ca0891b123506a9"


def audit(source):
    exact_file = Path(__file__).resolve().parents[1] / "exact_for_runs.json"
    size = source.stat().st_size
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if (size, digest) != (EXPECTED_BYTES, EXPECTED_SHA256):
        raise ValueError(f"Unexpected archive: {size} bytes, SHA-256 {digest}")
    frozen = frozen_bytes(exact_file, "e98b1f2cfe5949fd59a770c2345cec36918250ea339667d567fd2b5b1f185567")
    frozen_hash = hashlib.sha256(frozen).hexdigest()
    exact = {r["sha256"]: r for r in json.loads(frozen) if r["status"] == "Optimal"}
    counts, kinds, arm_counts = Counter(), Counter(), Counter()
    seen = set()
    contributors = []
    digest_on_read = hashlib.sha256()
    missing_examples_field = Counter()
    prefix_mismatches = checks = invalid = optimum_reached = maximum_saved = checked_prefixes = 0
    with source.open("rb") as stream:
        for lineno, raw in enumerate(stream, 1):
            digest_on_read.update(raw)
            record = json.loads(raw)
            job = record["job"]
            kind, arm = job["kind"], job["arm"]
            key = (kind, arm, job.get("window_seed"), job.get("width"), job["seed"], job["budget"])
            if key in seen:
                raise ValueError(f"Duplicate job at line {lineno}: {key}")
            seen.add(key)
            kinds[kind] += 1
            if kind != "anomaly":
                continue
            result = record["result"]
            if "counterexamples" not in result:
                missing_examples_field[arm] += 1
            examples = result.get("counterexamples", [])
            if not isinstance(examples, list):
                raise ValueError(f"Invalid counterexample list at line {lineno}")
            maximum_saved = max(maximum_saved, len(examples))
            checks += result.get("checks", 0)
            invalid += result.get("invalid", 0)
            local_counts = Counter()
            for entry in examples:
                unit, valid = entry["unit"], entry["valid"]
                if not isinstance(unit, str) or not isinstance(valid, bool):
                    raise ValueError(f"Malformed unit or validity flag at line {lineno}")
                counts[(unit, valid)] += 1
                if unit == "A5":
                    continue
                local_counts[(unit, valid)] += 1
                observed = entry["prefix"] + [entry["ext"]]
                target = exact[record["instance_sha256"]]["walk"]
                checked_prefixes += 1
                prefix_mismatches += observed != target[:len(observed)]
            if local_counts:
                arm_counts[arm] += 1
                optimum_reached += result.get("best") == exact[record["instance_sha256"]]["length"]
                contributors.append({
                    "jsonl_line": lineno, "job": job, "instance_sha256": record["instance_sha256"],
                    "certified_examples": sum(local_counts.values()),
                    "by_unit_and_validity": histogram(local_counts)
                })
    if digest_on_read.hexdigest() != digest:
        raise ValueError("File changed between digest verification and counting")
    return {
        "source_filename": source.name, "source_bytes": size, "source_sha256": digest,
        "frozen_tours_sha256": frozen_hash,
        "unique_jobs": len(seen), "jobs_by_kind": dict(kinds),
        "saved_anomaly_examples_by_unit_and_recorded_validity": histogram(counts),
        "jobs_without_counterexamples_field_by_arm": dict(missing_examples_field),
        "max_saved_examples_in_one_job": maximum_saved,
        "saved_certified_examples": sum(c for (u,v),c in counts.items() if u != "A5"),
        "unique_jobs_with_saved_certified_examples": len(contributors),
        "contributing_jobs_by_arm": dict(sorted(arm_counts.items())),
        "contributing_jobs_reaching_designated_optimal_value": optimum_reached,
        "saved_certified_prefixes_checked_against_designated_tour": checked_prefixes,
        "designated_tour_prefix_mismatches": prefix_mismatches,
        "issued_checks_recorded_in_anomaly_jobs": checks, "recorded_invalid": invalid,
        "contributing_jobs": contributors
    }


def histogram(counts):
    return [{"unit": u, "recorded_valid": ok, "count": n} for (u, ok), n in sorted(counts.items())]


def summary(result):
    counts = result["saved_anomaly_examples_by_unit_and_recorded_validity"]
    g6 = next(row["count"] for row in counts if row["unit"] == "G6" and row["recorded_valid"])
    runs = result["unique_jobs_with_saved_certified_examples"]
    return f"{g6:,} saved G6 cuts marked valid across {runs} runs"


if __name__ == "__main__":
    run(audit, "H1-recount.json", summary)
