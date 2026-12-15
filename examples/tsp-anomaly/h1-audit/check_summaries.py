"""Cross-check the public H1 summaries without reading the original run log."""
from collections import Counter
import json
from pathlib import Path

from verify_g6_witnesses import MANIFEST_SHA, RUN_SHA, checked_json, label

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(recount, audit):
    require(audit["source_sha256"] == recount["source_sha256"] == RUN_SHA, "declared source")
    require(audit["manifest_sha256"] == MANIFEST_SHA, "declared manifest")
    hashes = checked_json(HERE / "frozen-manifest.json", MANIFEST_SHA)["files"]

    def frozen(name):
        return checked_json(ROOT / name, hashes[name])

    matrix = frozen("examples/vns-tw/system.json")["constants"]["D"]
    family = {r["sha256"]: r for r in frozen("examples/tsp-anomaly/family2.json")["main"]}
    exact = {r["sha256"]: r for r in frozen("examples/tsp-anomaly/exact_for_runs.json")
             if r["status"] == "Optimal"}
    seen, cases = set(), set()
    coverage, sources = Counter(), Counter()
    prefixes = 0
    for group in audit["groups"]:
        key, rejected = group["instance_sha256"], group["rejected_prefix"]
        case = key, tuple(rejected)
        require(case not in cases, "duplicate case")
        cases.add(case)
        instance, tour = family[key], exact[key]["walk"]
        n = len(rejected)
        require(rejected == tour[:n], "designated prefix")
        cost, time = label(rejected, matrix, instance)
        require((cost, time) == (group["rejected_distance"], group["rejected_service_start"]), "cut label")
        optimum = label(tour, matrix, instance, close_tour=True)[0]
        require(optimum == exact[key]["length"] == group["designated_optimum"], "designated cost")
        witnesses = {w["id"]: w for w in group["witnesses"]}
        require(witnesses and len(witnesses) == len(group["witnesses"]), "witness identifiers")
        for witness in witnesses.values():
            by = witness["prefix"]
            require(set(by) == set(rejected) and by[-1] == rejected[-1], "G6 state")
            distance, arrival = label(by, matrix, instance)
            require((distance, arrival) == (witness["distance"], witness["service_start"]), "witness label")
            require(distance == cost and arrival < time, "expected equal cost and earlier service")
            completed = label(by + tour[n:], matrix, instance, close_tour=True)[0]
            require(completed == optimum == witness["completed_cost_with_designated_suffix"], "completion")
            prefixes += 1
        start = len(seen)
        for entry in group["coverage"]:
            line, source = entry["cut_line"], entry["best_walk_line"]
            require(source in witnesses[entry["witness_id"]]["best_walk_source_lines"], "witness line")
            origin = "same_run_best_walk" if line == source else "other_run_same_instance_best_walk"
            require(entry["source"] == origin, "source category")
            for index in entry["counterexample_indices"]:
                require(1 <= index <= 20 and (line, index) not in seen, "invalid or duplicate reference")
                seen.add((line, index))
                coverage[line, key] += 1
                sources[origin] += 1
        require(len(seen) - start == group["cut_count"], "group count")
    jobs = recount["contributing_jobs"]
    expected = {(j["jsonl_line"], j["instance_sha256"]): j["certified_examples"] for j in jobs}
    require(len(expected) == len(jobs) == recount["unique_jobs_with_saved_certified_examples"], "run count")
    require(dict(coverage) == expected, "per-run coverage")
    require(len(seen) == recount["saved_certified_examples"] ==
            recount["saved_certified_prefixes_checked_against_designated_tour"], "cut count")
    require(recount["designated_tour_prefix_mismatches"] == 0, "prefix mismatches")
    flags = [row for row in recount["saved_anomaly_examples_by_unit_and_recorded_validity"]
             if row["unit"] == "G6"]
    require(flags == [{"unit": "G6", "recorded_valid": True, "count": len(seen)}], "G6 validity flags")
    require(recount["recorded_invalid"] == 0, "invalid certificates reported by the native runs")
    require(dict(sources, total=len(seen)) == audit["saved_occurrences"], "source counts")
    require(len(cases) == audit["unique_instance_prefix_pairs"] and
            len({k for k, _ in cases}) == audit["unique_instances"], "case counts")
    return prefixes, len(cases), len(seen), len(coverage)


if __name__ == "__main__":
    summary = json.loads((HERE / "H1-recount.json").read_bytes())
    witnesses = json.loads((HERE / "G6-witnesses.json").read_bytes())
    n, cases, cuts, runs = check(summary, witnesses)
    print(f"Public summaries agree: {n} feasible G6 witnesses for {cases} cases, "
          f"{cuts:,} saved references in {runs} runs.")
    print("The source log and the precise witness used at each decision remain unchecked.")
