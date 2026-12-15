"""Enumerate all feasible starts for the two fixed four-city repair rules."""
import csv
import itertools
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "llm-context-pilot-v3"))
from budget import PRIMARY_BUDGET, candidate_length, inspect_state
from score import Evaluator


RULES = {
    name: {"bind": ["u", "argmin", "eligible", "slack", "id"],
           "emit": ["eligible-set", *terms]}
    for name, terms in (("narrow", ["u", "pred(u)"]),
                        ("wide", ["u", "pred(u)", "succ(u)"]))
}


def visible_packet(instance, start):
    """Build the K1 view from the input route only; traverse no other route."""
    data = instance.data
    depot = instance.depot
    route = depot + start + depot
    length = 0
    rows = []
    # For this fixture, elapsed time equals travel length and arrival cost.
    assert data["start_time"] == data["service_time"] == 0
    assert all(earliest == 0 for earliest, _ in data["windows"].values())
    for i, (a, b) in enumerate(zip(route, route[1:])):
        length += instance.cost.get(a + b, data["other_distinct_arc_cost"])
        if b != depot:
            deadline = data["windows"][b][1]
            rows.append({"id": b, "eligible": True, "pred": a, "succ": route[i + 2],
                         "arrival": length, "deadline": deadline, "slack": deadline - length})
    return {"tour": list(route), "length": length, "city_rows": rows,
            "precedence": [pair[:] for pair in data["precedence"]]}


def current_arc_times(packet):
    """Recover elapsed costs solely from the K1 view, including return to depot."""
    times = [0, *(row["arrival"] for row in packet["city_rows"]), packet["length"]]
    return [{"from": a, "to": b, "cost": times[i + 1] - times[i]}
            for i, (a, b) in enumerate(zip(packet["tour"], packet["tour"][1:]))]


def rule_evaluation(instance, start, name, optimum, optimal_tours, anchor_row):
    full_trial = instance.trial(RULES[name], start)
    selected = set(full_trial["selected"])
    expected_selection = {anchor_row["id"], anchor_row["pred"]}
    if name == "wide":
        expected_selection.add(anchor_row["succ"])
    assert selected == (expected_selection - {instance.depot})
    retained = "".join(c for c in start if c not in selected)
    compatible = [t for t in optimal_tours if "".join(c for c in t if c not in selected) == retained]
    result = inspect_state(instance, start, full_trial, PRIMARY_BUDGET)
    exact = result["exact"][PRIMARY_BUDGET]
    assert bool(compatible) == (full_trial["after_length"] == optimum)
    return {"selected": sorted(selected), "retained": retained,
            "pool_size": result["pool_size"], "feasible_candidates": full_trial["feasible_reinsertions"],
            "complete_best_tour": full_trial["best_tour"], "complete_length": full_trial["after_length"],
            "compatible_optima": compatible, "expected_length": exact["expected_length"],
            "probability_optimal": Fraction(exact["minimum_length_counts"].get(optimum, 0), exact["subsets"]),
            "subsets": exact["subsets"], "minimum_length_counts": exact["minimum_length_counts"],
            "replay": result["bounded_replay"]}


def evaluate_matrix(instance):
    permutations = ["".join(t) for t in itertools.permutations(sorted(instance.cities))]
    checked = {t: candidate_length(instance, t) for t in permutations}
    feasible = sorted(t for t, (_, ok) in checked.items() if ok)
    assert set(feasible) == set(instance.tours)
    optimum = min(checked[t][0] for t in feasible)
    optima = [t for t in feasible if checked[t][0] == optimum]
    starts = []
    for start in feasible:
        packet = visible_packet(instance, start)
        assert packet["length"] == checked[start][0]
        anchor = min(packet["city_rows"], key=lambda row: (row["slack"], row["id"]))
        cases = {name: rule_evaluation(instance, start, name, optimum, optima, anchor) for name in RULES}
        n, w = cases["narrow"], cases["wide"]
        assert set(n["selected"]) <= set(w["selected"])
        assert set(n["compatible_optima"]) <= set(w["compatible_optima"])
        advantage = w["expected_length"] - n["expected_length"]
        lock = ("both_retain_optimum" if n["compatible_optima"]
                else "wide_rescues" if w["compatible_optima"] else "both_locked")
        starts.append({"start": start, "packet": packet, "current_arcs": current_arc_times(packet),
                       "anchor": anchor["id"], **cases, "expected_advantage_narrow": advantage,
                       "winner": "narrow" if advantage > 0 else "wide" if advantage < 0 else "tie",
                       "equal_sets": n["selected"] == w["selected"], "lock": lock})
    meta = {"total_permutations": len(permutations), "feasible_starts": feasible,
            "infeasible_starts": [t for t in permutations if t not in feasible],
            "optimum": optimum, "optimal_tours": optima,
            "wins": dict(Counter(r["winner"] for r in starts)),
            "lock_counts": dict(Counter(r["lock"] for r in starts)),
            "equal_sets": sum(r["equal_sets"] for r in starts),
            "mean_length": {name: mean(r[name]["expected_length"] for r in starts) for name in RULES}}
    return meta, starts


def analyze():
    evaluator = Evaluator()
    matrices, starts = {}, []
    for matrix, instance in (("base", evaluator.dev), ("db8", evaluator.probe)):
        matrices[matrix], rows = evaluate_matrix(instance)
        starts.extend({"matrix": matrix, **r} for r in rows)
    return {"rules": RULES, "budget_per_rule_and_start": PRIMARY_BUDGET,
            "matrices": matrices, "starts": starts}


def main():
    result = analyze()
    (ROOT / "all_starts.json").write_bytes((json.dumps(result, indent=2, default=str) + "\n").encode())
    rows = []
    for r in result["starts"]:
        row = {k: r[k] for k in ("matrix", "start", "winner", "lock", "equal_sets", "expected_advantage_narrow")}
        row["start_length"] = r["packet"]["length"]
        for name in RULES:
            trial = r[name]
            for field in ("retained", "pool_size", "complete_length", "expected_length", "probability_optimal"):
                row[name + "_" + field] = trial[field]
            row[name + "_replay_tour"] = trial["replay"]["returned"]
            row[name + "_replay_length"] = trial["replay"]["length"]
        rows.append(row)
    with (ROOT / "all_starts.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(result["matrices"], default=str))


if __name__ == "__main__":
    main()
