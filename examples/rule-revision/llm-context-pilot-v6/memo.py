"""Cold within-matrix reuse of a versioned scalar precedence bound."""
import csv
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
V5 = ROOT.parent / "llm-context-pilot-v5"
V4 = ROOT.parent / "llm-context-pilot-v4"
sys.path.insert(0, str(V5))
from cost import counted, curve, setup
from pooled import rotations
from predict import precedence_bound, removal_sets
from budget import bounded_replay
from score import Evaluator, FIXTURE


def make_scope(matrix):
    # The fixture pins the immutable four-city matrices/precedence and charter K1.
    if matrix not in ("base", "db8"):
        raise ValueError("unknown matrix revision")
    return (matrix, "K1", "four-city/B-before-A", "degree-bound-v1")


class BoundRecord(NamedTuple):
    scope: tuple
    retained: str
    source_start: str
    bound: int


def compatible_witness(wide, witnesses):
    return min(((w["length"], w["order"]) for w in witnesses
                if "".join(c for c in w["order"] if c in wide) == wide), default=None)


class BoundMemo:
    def __init__(self, instance, scope):
        self.instance = instance
        self.scope = scope
        self.entries = {}

    def decide(self, scope, start, narrow, wide, witnesses):
        if scope != self.scope:
            raise ValueError("memo used outside its matrix or criterion revision")
        record = self.entries.get(narrow)
        hit = record is not None
        if hit:
            if record.scope != scope or record.retained != narrow:
                raise ValueError("invalid provenance for cached bound")
        else:
            result = precedence_bound(self.instance, narrow)
            record = BoundRecord(scope, narrow, start, result["bound"])
            self.entries[narrow] = record
        best = compatible_witness(wide, witnesses)
        return best is not None and best[0] < record.bound, record, hit, best


def load(path):
    return json.loads(path.read_bytes())


def evaluate_matrix(label, instance, orders, prev, archived, original_cost, original_pool):
    scope = make_scope(label)
    witnesses, initial = setup(instance, orders)
    measured = counted(instance)
    memo = BoundMemo(measured, scope)
    sources = {}
    events, traces, curves, wide_curves = [], [], [], []
    for d in sorted(prev, key=lambda item: item["start"]):
        start, packet = d["start"], d["packet"]
        narrow, wide = removal_sets(packet)
        full_proof = d["certificate"]
        assert witnesses == d["input_witnesses"]
        widen = False
        event = {"start": start, "retained_narrow": narrow, "retained_wide": wide,
                 "cache": "skipped", "bound_event": None, "bound": None,
                 "witness": None, "matrix_bound_reads": 0, "probes": 0, "insertions": 0}
        if narrow != wide:
            before = measured.cost.reads
            widen, record, hit, witness = memo.decide(scope, start, narrow, wide, witnesses)
            delta = measured.cost.reads - before
            if not hit:
                assert narrow not in sources and delta > 0
                sources[narrow] = start
            else:
                assert delta == 0 and sources[narrow] != start
            assert sources[narrow] == record.source_start and record.bound == full_proof["bound"]
            expected = (full_proof["witness_length"], full_proof["witness_order"])
            assert (witness or (None, None)) == expected
            event.update(cache="hit" if hit else "miss", bound_event=record.source_start,
                         bound=record.bound, witness=witness, matrix_bound_reads=delta,
                         probes=1, insertions=int(not hit))
        assert widen == full_proof["certified_narrow_lock"]
        action = "wide" if widen else "narrow"
        event["action"] = action
        events.append(event)
        ref = archived[start][action]
        pool, c = curve(instance, start, packet, wide if widen else narrow)
        curves.append(c)
        if widen:
            wide_curves.append(c)
        else:
            wide_curves.append(curve(instance, start, packet, wide)[1])
        replay_instance = counted(instance)
        trace = bounded_replay(replay_instance, start, pool, 12)
        assert replay_instance.cost.reads == 60 and trace == ref["replay"]
        assert c[-1] == Fraction(ref["expected_length"])
        traces.append({"start": start, "selected_action": action, "fixed12": trace})
    tally = Counter(e["cache"] for e in events)
    probes, writes = sum(e["probes"] for e in events), sum(e["insertions"] for e in events)
    bounds = measured.cost.reads
    assert probes == tally["hit"] + tally["miss"] and writes == tally["miss"] == len(memo.entries)
    assert sum(e["matrix_bound_reads"] for e in events) == bounds
    # Explicitly reject a scope change before any new bound read or insertion.
    try:
        memo.decide(make_scope("db8" if label == "base" else "base"), "", "", "", [])
    except ValueError:
        pass
    else:
        raise AssertionError("invalid scope was accepted")
    assert measured.cost.reads == bounds and len(memo.entries) == writes
    quality = mean(c[12] for c in curves)
    assert quality == Fraction(original_cost["certificate"]["mean_expected_length"])
    overhead = initial + bounds
    fixed = {}
    pooled = {}
    choices = [("wide", 0, 0, wide_curves),
               ("uncached", int(original_pool["certificate"]["decision_reads"]), 0, curves),
               ("memo_matrix_reads", overhead, 0, curves),
               ("memo_priced_access", overhead, probes+writes, curves)]
    for name, matrix_reads, extra, values in choices:
        bill = matrix_reads + extra
        attempts = (600 - bill) // 5
        expected, detail = rotations(attempts, values)
        fixed[name] = {"decision_matrix_reads": matrix_reads, "memo_price_units": extra,
                       "repair_attempts": 120, "total_matrix_reads": matrix_reads + 600,
                       "charged_units": bill + 600, "expected_length": mean(c[12] for c in values)}
        pooled[name] = {"decision_matrix_reads": matrix_reads, "memo_price_units": extra,
                        "repair_attempts": attempts, "total_matrix_reads": matrix_reads + 5*attempts,
                        "charged_units": bill + 5*attempts, "unused_units": 600-bill-5*attempts,
                        "expected_length": expected, "rotations": detail}
    for name, orig in [("wide", "wide"), ("uncached", "certificate")]:
        assert pooled[name]["expected_length"] == Fraction(original_pool[orig]["expected_length"])
    limit = original_pool["certificate"]["derived_break_even"]["wide"]
    min_trials = next(n for n in range(121)
                      if rotations(n, curves)[0] < pooled["wide"]["expected_length"])
    assert min_trials == limit["minimum_attempts_for_strict_gain"]
    return {"scope": scope, "start_order": [e["start"] for e in events], "events": events,
            "counts": {"positive": sum(e["action"] == "wide" for e in events),
                       "negative": sum(e["cache"] != "skipped" and e["action"] == "narrow" for e in events),
                       "skipped": tally["skipped"], "hits": tally["hit"], "misses": tally["miss"],
                       "probes": probes, "insertions": writes, "setup_matrix_reads": initial,
                       "bound_matrix_reads": bounds, "decision_matrix_reads": overhead,
                       "uncached_decision_matrix_reads": choices[1][1]},
            "records": [r._asdict() for r in memo.entries.values()], "fixed12": fixed,
            "pooled600": pooled, "break_even_check": limit, "fixed12_replays": traces}


def main():
    ev = Evaluator()
    fixture = load(FIXTURE)
    orders = next(e["starts"] for e in fixture["illustrative_events"] if e["id"] == "E01")
    decisions = load(V4 / "decisions.json")
    archived = load(V4 / "all_starts.json")["starts"]
    original_cost = load(V5 / "cost.json")["summary"]
    original_pool = load(V5 / "pooled.json")
    results = {}
    trace_csv = []
    price_csv = []
    for label, instance in (("base", ev.dev), ("db8", ev.probe)):
        prev = [x for x in decisions if x["matrix"] == label]
        records = {x["start"]: x for x in archived if x["matrix"] == label}
        assert len(records) == len(prev) == 10
        result = evaluate_matrix(label, instance, orders, prev, records,
                                 original_cost[label]["twelve_reinsertions"], original_pool[label])
        results[label] = result
        trace_csv.extend({"matrix": label, **event} for event in result["events"])
        for regime in ("fixed12", "pooled600"):
            for policy, fields in result[regime].items():
                price_csv.append({"matrix": label, "regime": regime, "policy": policy,
                                  **{k: fields[k] for k in ("decision_matrix_reads","memo_price_units",
                                      "repair_attempts","total_matrix_reads","charged_units","expected_length")}})
    for filename, rows in (("events.csv", trace_csv), ("summary.csv", price_csv)):
        with (ROOT / filename).open("w", newline="", encoding="utf8") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (ROOT / "memo.json").write_bytes((json.dumps(results, indent=2, default=str)+"\n").encode())
    for label, result in results.items():
        print(label, result["counts"])
        for policy, row in result["pooled600"].items():
            print(policy, row["repair_attempts"], f'{float(row["expected_length"]):.9f}')


if __name__ == "__main__":
    main()
