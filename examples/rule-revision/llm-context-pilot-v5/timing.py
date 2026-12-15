"""Time the fixed-12 policies on fresh ten-tour batches, including the certificate path."""
import gc
import itertools
import json
import platform
import random
import sys
import time
from pathlib import Path
from statistics import median, quantiles
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "llm-context-pilot-v4"))
from predict import certificate, feasible, removal_sets
from all_starts import visible_packet
from budget import candidate_length, priority


POLICIES = ("narrow", "wide", "certificate")
ROUNDS = 15
REPEATS = 256
WARMUP_BATCHES = 12
SEED = 20261208


def fixtures():
    data = json.loads((ROOT.parent / "llm-ontology-context-example.json").read_bytes())
    dev = data["instances"]["development"]
    witnesses = next(e["starts"] for e in data["illustrative_events"] if e["id"] == "E01")
    orders = ["".join(p) for p in itertools.permutations(sorted(dev["cities"]))]
    result = {}
    for matrix, change in (("base", {}), ("db8", data["instances"]["probe"]["override"])):
        costs = dict.fromkeys(dev["arc_cost_one"], 1)
        costs.update(dict.fromkeys(dev["arc_cost_two"], 2))
        costs.update(change)
        instance = SimpleNamespace(cost=costs, data=dev, depot=dev["depot"])
        starts = []
        for tour in orders:
            packet = visible_packet(instance, tour)
            if feasible(packet):
                ordered = sorted(orders, key=lambda t: priority(tour, t))
                starts.append((tour, packet, ordered))
        assert len(starts) == 10
        result[matrix] = (instance, starts, witnesses)
    return result


def repair(instance, start, initial_length, kept, orders):
    # In this four-city fixture a selector retains one or two cities, always in tour order.
    if len(kept) == 2:
        a, b = kept
        orders = (tour for tour in orders if tour.index(a) < tour.index(b))
    else:
        assert len(kept) == 1
    best, best_length = start, initial_length
    count = 0
    for tour in itertools.islice(orders, 12):
        cost, is_feasible = candidate_length(instance, tour)
        if is_feasible and (cost, tour != start, tour) < (best_length, best != start, best):
            best, best_length = tour, cost
        count += 1
    assert count == 12
    return best, best_length


def batch(policy, instance, starts, witness_routes):
    if policy == "certificate":
        witnesses = []
        for tour in witness_routes:
            packet = visible_packet(instance, tour)
            if feasible(packet):
                witnesses.append({"order": tour, "length": packet["length"]})
    outcomes = []
    for start, packet, orders in starts:
        narrow, wide = removal_sets(packet)
        if policy == "wide":
            kept = wide
        elif policy == "certificate" and narrow != wide:
            proof = certificate(packet, instance, witnesses)
            kept = wide if proof["certified_narrow_lock"] else narrow
        else:
            kept = narrow
        outcomes.append(repair(instance, start, packet["length"], kept, orders))
    return outcomes


def verify(cases):
    prior = ROOT.parent / "llm-context-pilot-v4"
    archive = json.loads((prior / "all_starts.json").read_bytes())["starts"]
    decisions = json.loads((prior / "decisions.json").read_bytes())
    cert = {(r["matrix"], r["start"]): r["certificate"]["certified_narrow_lock"] for r in decisions}
    lengths = {}
    for matrix, case in cases.items():
        rows = sorted((r for r in archive if r["matrix"] == matrix), key=lambda r: r["start"])
        assert [r["start"] for r in rows] == [s[0] for s in case[1]]
        lengths[matrix] = {}
        for policy in POLICIES:
            actual = batch(policy, *case)
            chosen = [(("wide" if cert[matrix, row["start"]] else "narrow")
                       if policy == "certificate" else policy) for row in rows]
            expected = [(row[k]["replay"]["returned"], row[k]["replay"]["length"])
                        for row, k in zip(rows, chosen)]
            assert actual == expected
            lengths[matrix][policy] = sum(length for _, length in actual) / len(actual)
    return lengths


def distribution(values):
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    return {"median": median(values), "q1": q1, "q3": q3}


def main():
    cases = fixtures()
    fixed_order_mean = verify(cases)
    rng = random.Random(SEED)
    clocks = {"cpu": time.process_time_ns, "wall": time.perf_counter_ns}
    rounds = []
    # The microbenchmark uses acyclic objects. Suppress interpreter GC pauses in every arm.
    gc.collect()
    gc.disable()
    try:
        for case in cases.values():
            for policy in POLICIES:
                for _ in range(WARMUP_BATCHES):
                    batch(policy, *case)
        for number in range(ROUNDS):
            schedule = list(itertools.product(cases.keys(), POLICIES))
            rng.shuffle(schedule)
            measurements = {matrix: {} for matrix in cases}
            for matrix, policy in schedule:
                case = cases[matrix]
                wall0, cpu0 = clocks["wall"](), clocks["cpu"]()
                for _ in range(REPEATS):
                    batch(policy, *case)
                cpu_ns, wall_ns = clocks["cpu"]() - cpu0, clocks["wall"]() - wall0
                measurements[matrix][policy] = {"cpu": cpu_ns, "wall": wall_ns}
            rounds.append({"round": number + 1, "schedule": schedule, "total_ns": measurements})
    finally:
        gc.enable()
    summary = {}
    for matrix in cases:
        result = {}
        for clock in clocks:
            series = {p: [r["total_ns"][matrix][p][clock] / (REPEATS * 1000) for r in rounds]
                      for p in POLICIES}
            pairs = {}
            for baseline in ("narrow", "wide"):
                paired = list(zip(series["certificate"], series[baseline]))
                pairs[baseline] = {"ratio": distribution([g / x for g, x in paired]),
                                   "extra_us_per_ten_starts": distribution([g - x for g, x in paired])}
            result[clock] = {"us_per_ten_starts": {p: distribution(series[p]) for p in POLICIES},
                             "certificate_vs_baseline": pairs}
        summary[matrix] = result
    out = {
        "method": "fixed-12 complete 10-start batch; fresh gated witnesses checked once, original v4 certificate "
                  "called on six distinct choices, all negative checks included. Common K1 inputs and SHA priority "
                  "sequences provided. Includes rule selection, compatibility filtering, 120 feasibility/length "
                  "checks, incumbent updates. Excludes packet/priority preparation, imports, archive I/O and tracing.",
        "matrix_labels": list(cases), "rounds": ROUNDS, "batches_per_cell": REPEATS,
        "warmup_batches_per_cell": WARMUP_BATCHES, "seed": SEED,
        "python": platform.python_version(), "platform": platform.system() + " " + platform.release(),
        "architecture": platform.machine(), "gc_disabled_in_all_arms": True,
        "clock_resolution_seconds": {k: time.get_clock_info(v).resolution
                                     for k, v in [("cpu", "process_time"), ("wall", "perf_counter")]},
        "fixed_hash_order_mean_length_for_verification": fixed_order_mean,
        "summary": summary, "samples": rounds,
    }
    (ROOT / "timing.json").write_bytes((json.dumps(out, indent=2) + "\n").encode())
    for m in cases:
        print(m, "cpu microseconds per ten starts:",
              {p: round(s["median"], 2) for p, s in summary[m]["cpu"]["us_per_ten_starts"].items()})


if __name__ == "__main__":
    main()
