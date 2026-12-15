"""Time complete, cold-cache ten-start batches on a common candidate ordering."""
import gc
import itertools
import json
import platform
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "llm-context-pilot-v5"))
import timing as previous
from memo import BoundMemo, make_scope


POLICIES = ("wide", "certificate", "memo")


def memo_batch(matrix, instance, starts, witness_routes, audit=None):
    scope = make_scope(matrix)
    cache = BoundMemo(instance, scope)
    witnesses = []
    for start in witness_routes:
        packet = previous.visible_packet(instance, start)
        if previous.feasible(packet):
            witnesses.append({"order": start, "length": packet["length"]})
    outcomes = []
    for start, packet, orders in starts:
        narrow, wide = previous.removal_sets(packet)
        kept = narrow
        if narrow != wide:
            # The original certificate independently derives its retained sets.
            n, w = previous.removal_sets(packet)
            widen, record, hit, witness = cache.decide(scope, start, n, w, witnesses)
            if widen:
                kept = wide
            if audit is not None:
                audit.append({"start": start, "key": record.retained, "source": record.source_start,
                              "hit": hit, "bound": record.bound, "witness": witness, "widen": widen})
        outcomes.append(previous.repair(instance, start, packet["length"], kept, orders))
    return outcomes


def batch(policy, matrix, case):
    if policy == "memo":
        return memo_batch(matrix, *case)
    return previous.batch(policy, *case)


def verify(cases):
    legacy = previous.verify(cases)
    info = {}
    for matrix, case in cases.items():
        audit = []
        memo_out = memo_batch(matrix, *case, audit)
        plain_out = previous.batch("certificate", *case)
        assert memo_out == plain_out
        assert len(audit) == 6 and {x["start"] for x in audit if x["widen"]} == {"BADC", "DBAC"}
        assert sum(x["hit"] for x in audit) == 2
        assert all((x["source"] != x["start"]) == bool(x["hit"]) for x in audit)
        info[matrix] = {"mean_length": {**{p: legacy[matrix][p] for p in ("wide", "certificate")},
                                         "memo": sum(v for _, v in memo_out)/len(memo_out)},
                        "cold_cache_consultations": audit}
    return info


def measure(cases):
    rng = random.Random(previous.SEED)
    samples = []
    gc.collect()
    gc.disable()
    try:
        for matrix, case in cases.items():
            for policy in POLICIES:
                for _ in range(previous.WARMUP_BATCHES):
                    batch(policy, matrix, case)
        for number in range(previous.ROUNDS):
            schedule = list(itertools.product(cases, POLICIES))
            rng.shuffle(schedule)
            times = {m: {} for m in cases}
            for m, p in schedule:
                case = cases[m]
                start_wall, start_cpu = time.perf_counter_ns(), time.process_time_ns()
                for _ in range(previous.REPEATS):
                    batch(p, m, case)
                cpu = time.process_time_ns() - start_cpu
                wall = time.perf_counter_ns() - start_wall
                times[m][p] = {"cpu": cpu, "wall": wall}
            samples.append({"round": number+1, "schedule": schedule, "total_ns": times})
    finally:
        gc.enable()
    return samples


def summarize(cases, samples):
    summary = {}
    for m in cases:
        summary[m] = {}
        for clock in ("cpu", "wall"):
            observed = {p: [row["total_ns"][m][p][clock] / (1000 * previous.REPEATS) for row in samples]
                        for p in POLICIES}
            paired = {}
            for reference in ("wide", "certificate"):
                pairs = list(zip(observed["memo"], observed[reference]))
                paired[reference] = {"ratio": previous.distribution([v / w for v, w in pairs]),
                                     "extra_us_per_ten_starts": previous.distribution([v-w for v, w in pairs])}
            summary[m][clock] = {"us_per_ten_starts": {p: previous.distribution(v) for p,v in observed.items()},
                                 "memo_vs": paired}
    return summary


def main():
    cases = previous.fixtures()
    checked = verify(cases)
    samples = measure(cases)
    output = {
        "scope": "Ten supplied starts per matrix, in alphabetical order, 12 reinsertion trials per start "
                 "under the previous fixed SHA priority. Fresh per-batch memo and witness validation. "
                 "Both certificate implementations derive retained sets independently inside the checker. "
                 "Includes scope creation/validation, key construction, lookup on hit and miss, record "
                 "construction/insertion, witness selection/test and complete repairs. No file access, "
                 "input packet/priority preparation, analyst checks or audit serialization in timed work.",
        "python": platform.python_version(), "platform": platform.system() + " " + platform.release(),
        "architecture": platform.machine(), "gc_disabled_in_all_arms": True,
        "seed": previous.SEED, "rounds": previous.ROUNDS, "batches_per_cell": previous.REPEATS,
        "warmup_batches_per_cell": previous.WARMUP_BATCHES,
        "clock_resolution_seconds": {k: time.get_clock_info(v).resolution for k,v in
                                     [("cpu", "process_time"), ("wall", "perf_counter")]},
        "fixed_order_verification": checked, "summary": summarize(cases, samples), "samples": samples,
    }
    (ROOT/"timing_memo.json").write_bytes((json.dumps(output, indent=2) + "\n").encode())
    for m, clocks in output["summary"].items():
        for clock, result in clocks.items():
            print(m, clock, "memo / wide", result["memo_vs"]["wide"]["ratio"],
                  "memo / uncached", result["memo_vs"]["certificate"]["ratio"])


if __name__ == "__main__":
    main()
