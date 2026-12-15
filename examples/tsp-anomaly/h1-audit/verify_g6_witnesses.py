"""Verify G6 dominance using prefixes of archived best tours on the same instance."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from audit_io import frozen_bytes, run

RUN_SHA = "6bd43f3d22866424d906f5ca5d477ace28ede5ddf2332d598ca0891b123506a9"
MANIFEST_SHA = "a936bd060ce8f05867bdb3b5e3825f70ca95f93bbc7b3a821f6afbb916148ddc"


def checked_json(path, digest):
    return json.loads(frozen_bytes(path, digest))


def label(route, matrix, instance, close_tour=False):
    """Compute (distance, service-start time); reject infeasible prefixes."""
    n = len(matrix)
    if not route or route[0] != 0 or len(set(route)) != len(route):
        raise ValueError("Invalid depot or repeated city")
    if any(type(city) is not int or not 0 <= city < n for city in route):
        raise ValueError("Invalid city")
    positions = {city: i for i, city in enumerate(route)}
    for before, after in instance["PAIRS"]:
        if after in positions and (before not in positions or positions[before] >= positions[after]):
            raise ValueError("Precedence violation")
    if close_tour and len(route) != n:
        raise ValueError("Incomplete tour")
    distance = time = 0
    stops = (*route, 0) if close_tour else route
    for start, end in zip(stops, stops[1:]):
        distance += matrix[start][end]
        time = max(time + matrix[start][end], instance["A"][end])
        if time > instance["B"][end]:
            raise ValueError("Time-window violation")
    return distance, time


def load_records(source):
    cuts = defaultdict(lambda: defaultdict(list))
    tours = defaultdict(dict)
    jobs = set()
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        for line, data in enumerate(stream, 1):
            digest.update(data)
            rec = json.loads(data)
            job = rec["job"]
            key = (job["kind"], job["arm"], job.get("window_seed"), job.get("width"),
                   job["seed"], job["budget"])
            if key in jobs:
                raise ValueError(f"Duplicate job on line {line}")
            jobs.add(key)
            if job["kind"] != "anomaly":
                continue
            instance_id = rec["instance_sha256"]
            result = rec["result"]
            if result.get("best_walk") is not None:
                tours[instance_id][line] = (tuple(result["best_walk"]), result["best"])
            for index, cut in enumerate(result.get("counterexamples", []), 1):
                if cut["unit"] == "G6":
                    rejected = tuple(cut["prefix"]) + (cut["ext"],)
                    cuts[(instance_id, rejected)][line].append(index)
    if digest.hexdigest() != RUN_SHA:
        raise ValueError("Unexpected JSONL digest")
    return cuts, tours


def audit(source):
    here = Path(__file__).resolve()
    repo = here.parents[3]
    manifest = checked_json(here.with_name("frozen-manifest.json"), MANIFEST_SHA)["files"]

    def frozen(name):
        return checked_json(repo / name, manifest[name])

    matrix = frozen("examples/vns-tw/system.json")["constants"]["D"]
    instances = {r["sha256"]: r for r in frozen("examples/tsp-anomaly/family2.json")["main"]}
    exact = {r["sha256"]: r for r in frozen("examples/tsp-anomaly/exact_for_runs.json")
             if r["status"] == "Optimal"}
    cuts, tours = load_records(source)
    groups = []
    counts = Counter()
    runs = defaultdict(set)
    for (iid, rejected), entries in sorted(cuts.items()):
        instance = instances[iid]
        body = {k: instance[k] for k in ("seed", "half_width", "A", "B", "PAIRS")}
        if hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != iid:
            raise ValueError("Instance identifier mismatch")
        n = len(rejected)
        reference = tuple(exact[iid]["walk"])
        if reference[:n] != rejected:
            raise ValueError("Archived extension differs from the designated optimal tour")
        target = label(rejected, matrix, instance)
        opt_cost = exact[iid]["length"]
        if label(reference, matrix, instance, close_tour=True)[0] != opt_cost:
            raise ValueError("Designated tour length mismatch")
        witnesses = {}
        by_line = {}
        for line, (tour, stored_cost) in sorted(tours[iid].items()):
            prefix = tour[:n]
            if len(prefix) != n or prefix[-1] != rejected[-1] or set(prefix) != set(rejected):
                continue
            value = label(prefix, matrix, instance)
            if value[0] > target[0] or value[1] > target[1] or value == target:
                continue
            if label(tour, matrix, instance, close_tour=True)[0] != stored_cost:
                raise ValueError(f"Wrong archived tour cost on line {line}")
            if prefix not in witnesses:
                joined = prefix + reference[n:]
                joined_cost = label(joined, matrix, instance, close_tour=True)[0]
                if joined_cost != opt_cost:
                    raise ValueError("The replacement and the original suffix disagree with the optimum")
                witnesses[prefix] = {
                    "id": len(witnesses) + 1, "prefix": prefix, "distance": value[0],
                    "service_start": value[1], "completed_cost_with_designated_suffix": joined_cost,
                    "best_walk_source_lines": []
                }
            witnesses[prefix]["best_walk_source_lines"].append(line)
            by_line[line] = witnesses[prefix]["id"]
        coverage = []
        for line, indices in sorted(entries.items()):
            if line in by_line:
                source = line
                origin = "same_run_best_walk"
            elif by_line:
                source = min(by_line)
                origin = "other_run_same_instance_best_walk"
            else:
                source = None
                origin = "no_witness"
            counts[origin] += len(indices)
            counts["total"] += len(indices)
            runs["total"].add(line)
            runs[origin].add(line)
            coverage.append({"cut_line": line, "counterexample_indices": indices, "source": origin,
                             "best_walk_line": source, "witness_id": by_line.get(source)})
        groups.append({"instance_sha256": iid, "window_seed": instance["seed"],
                       "window_half_width": instance["half_width"], "cut_count": sum(map(len,entries.values())),
                       "rejected_prefix": rejected, "rejected_distance": target[0], "rejected_service_start": target[1],
                       "designated_optimum": opt_cost, "witnesses": list(witnesses.values()), "coverage": coverage})
    return {"source_sha256": RUN_SHA, "manifest_sha256": MANIFEST_SHA, "unique_instances": len({i for i,_ in cuts}),
            "unique_instance_prefix_pairs": len(groups), "saved_occurrences": dict(counts),
            "distinct_cut_runs_by_category_may_overlap": {k:len(v) for k,v in runs.items()},
            "fields": {"candidate_source":"result.best_walk of a run with the same instance_sha256",
                       "indices":"JSONL lines and indices in result.counterexamples start at one",
                       "interpretation":"A feasible dominating prefix in a saved tour gives an independent witness. "
                                        "Identifying the prefix used by the native checker requires evidence linked to the cut."},
            "groups": groups}


def summary(result):
    groups = result["groups"]
    confirmed = sum(bool(group["witnesses"]) for group in groups)
    counts = result["saved_occurrences"]
    same_run = counts.get("same_run_best_walk", 0)
    other_run = counts.get("other_run_same_instance_best_walk", 0)
    return (f"G6 dominance verified for {confirmed}/{len(groups)} cases on "
            f"{result['unique_instances']} instances, covering {same_run + other_run:,} cuts "
            f"({same_run:,} same-run and {other_run:,} other-run witnesses)")


if __name__ == "__main__":
    run(audit, "G6-witnesses.json", summary)
