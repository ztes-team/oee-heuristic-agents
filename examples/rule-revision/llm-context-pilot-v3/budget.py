"""Replay the four-city selector proposals at a matched budget of candidate reinsertions."""
import csv
import hashlib
import itertools
import json
import math
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parent
V1 = ROOT.parent / "llm-context-pilot-v1"
V2 = ROOT.parent / "llm-context-pilot-v2"
sys.path.insert(0, str(V1))
from score import Evaluator, FIXTURE, parse_response


ARMS = ("no_feedback", "aggregate", "linked", "history")
PRIMARY_BUDGET = 12


def read_json(path):
    return json.loads(path.read_bytes())


def candidate_length(instance, tour):
    """Return travel length and feasibility, including both windows and precedence."""
    data = instance.data
    route = instance.depot + tour + instance.depot
    clock, length = data["start_time"], 0
    feasible = all(tour.index(a) < tour.index(b) for a, b in data["precedence"])
    for a, b in zip(route, route[1:]):
        cost = instance.cost.get(a + b, data["other_distinct_arc_cost"])
        length += cost
        clock += cost
        if b != instance.depot:
            earliest, latest = data["windows"][b]
            clock = max(earliest, clock)
            feasible = feasible and clock <= latest
            clock += data["service_time"]
    return length, feasible


def neighborhood(start, selected):
    retained = tuple(city for city in start if city not in selected)
    return ["".join(order) for order in itertools.permutations(sorted(start))
            if tuple(c for c in order if c not in selected) == retained]


def priority(start, tour):
    label = f"budget-v1|{start}|{tour}".encode("ascii")
    return hashlib.sha256(label).digest(), tour


def bounded_replay(instance, start, ordered_pool, budget):
    best = start
    best_length = instance.tours[start][0]
    trace = []
    for tour in ordered_pool[:budget]:
        length, feasible = candidate_length(instance, tour)
        if feasible and (length, tour != start, tour) < (best_length, best != start, best):
            best, best_length = tour, length
        trace.append({"candidate": tour, "travel_length": length, "feasible": feasible,
                      "incumbent": best, "incumbent_length": best_length})
    assert len(trace) == budget
    return {"examined": budget, "returned": best, "length": best_length, "trace": trace}


def exact_minimum(cost_counts, budget):
    """Effective costs already apply fallback to the supplied incumbent.

    From a pool of N containing m items at cost x, and G items above x, the
    number of B-subsets with minimum x is C(G+m,B)-C(G,B).
    """
    n = sum(cost_counts.values())
    total_subsets = math.comb(n, budget)
    above = n
    counts = {}
    for cost, multiplicity in sorted(cost_counts.items()):
        at_or_above = above
        above -= multiplicity
        count = math.comb(at_or_above, budget) - math.comb(above, budget)
        if count:
            counts[cost] = count
    assert sum(counts.values()) == total_subsets
    expected = Fraction(sum(c * n for c, n in counts.items()), total_subsets)
    p7 = Fraction(counts.get(7, 0), total_subsets)
    return {"expected_length": expected, "probability_7": p7,
            "subsets": total_subsets, "minimum_length_counts": counts}


def inspect_state(instance, start, full_trial, ceiling):
    selected = full_trial["selected"]
    pool = neighborhood(start, selected)
    incumbent = instance.tours[start][0]
    assert ceiling <= len(pool) == full_trial["candidate_reinsertions"]
    assert start in pool and len(pool) == len(set(pool))
    observed = []
    counts = Counter()
    for tour in pool:
        length, feasible = candidate_length(instance, tour)
        assert feasible == (tour in instance.tours)
        if feasible:
            assert instance.tours[tour][0] == length
            observed.append((length, tour != start, tour))
        counts[min(length, incumbent) if feasible else incumbent] += 1
    assert len(observed) == full_trial["feasible_reinsertions"]
    assert min(observed) == (full_trial["after_length"], full_trial["best_tour"] != start,
                             full_trial["best_tour"])
    ordered = sorted(pool, key=lambda tour: priority(start, tour))
    return {"start": start, "selected": selected, "pool_size": len(pool),
            "incumbent_length": incumbent, "full_length": full_trial["after_length"],
            "exact": {b: exact_minimum(counts, b) for b in range(1, ceiling + 1)},
            "bounded_replay": bounded_replay(instance, start, ordered, ceiling)}


def program_result(evaluator, body, archived, ceiling):
    original = evaluator.score_body(body)
    assert original["development"] == archived["development"] and original["probe"] == archived["probe"]
    dev = [inspect_state(evaluator.dev, row["start"], row, ceiling) for row in original["development"]]
    probe = inspect_state(evaluator.probe, evaluator.probe_start, original["probe"], ceiling)
    metrics = {}
    for b in range(1, ceiling + 1):
        metrics[b] = {
            "probe_length": probe["exact"][b]["expected_length"],
            "probe_probability_7": probe["exact"][b]["probability_7"],
            "dev_mean_gain": mean(s["incumbent_length"] - s["exact"][b]["expected_length"] for s in dev),
        }
    return {"body": body, "development": dev, "probe": probe, "metrics": metrics}


def analyze():
    evaluator = Evaluator()
    programs = []
    inputs = []
    for root in (V1, V2):
        archived = {row["id"]: row for row in read_json(root / "results.json")["runs"]}
        jobs = read_json(root / "design.json")["jobs"]
        assert set(archived) == {job["id"] for job in jobs}
        for job in jobs:
            slug = job["id"]
            payload = (root / "runs" / slug / "answer.txt").read_bytes()
            digest = hashlib.sha256(payload).hexdigest()
            original = archived[slug]
            assert original["valid"] and original["arm"] == job["arm"]
            assert digest == original["answer_sha256"]
            body = parse_response(payload.decode())
            assert body == original["body"]
            inputs.append((slug, job["arm"], digest, body, original))
    minimum_pool = min(len(neighborhood(row["start"], row["selected"]))
                       for _, _, _, _, original in inputs
                       for row in [*original["development"], original["probe"]])
    assert minimum_pool == PRIMARY_BUDGET
    assert Counter(arm for _, arm, _, _, _ in inputs) == {arm: 5 for arm in ARMS}
    for slug, arm, digest, body, original in inputs:
        programs.append({"id": slug, "arm": arm, "answer_sha256": digest,
                         **program_result(evaluator, body, original, PRIMARY_BUDGET)})
    parent = read_json(FIXTURE)["requests"]["revision"]["base_body"]
    parent_result = program_result(evaluator, parent, evaluator.score_body(parent), 4)
    assert all(state["pool_size"] == 4 for state in parent_result["development"] + [parent_result["probe"]])
    summary = []
    for b in range(1, PRIMARY_BUDGET + 1):
        for arm in ARMS:
            group = [p["metrics"][b] for p in programs if p["arm"] == arm]
            summary.append({"budget": b, "arm": arm, "archived_rules": len(group),
                            **{key: mean(s[key] for s in group) for key in group[0]}})
    return {"uniform_order_arm_summary": summary, "programs": programs, "parent_b1_to_b4": parent_result}


def main():
    results = analyze()
    serialized = json.dumps(results, default=str, indent=2, ensure_ascii=True)
    (ROOT / "results.json").write_bytes((serialized + "\n").encode())
    with (ROOT / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        rows = results["uniform_order_arm_summary"]
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in results["uniform_order_arm_summary"]:
        if row["budget"] == PRIMARY_BUDGET:
            print(row["arm"], *(f"{row[k]} ({float(row[k]):.6f})" for k in
                                ("probe_length", "probe_probability_7", "dev_mean_gain")))


if __name__ == "__main__":
    main()
