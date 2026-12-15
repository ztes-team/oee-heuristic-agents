"""Charge the existing certificate and compare three fixed four-city policies."""
import csv
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
V4 = ROOT.parent / "llm-context-pilot-v4"
sys.path.insert(0, str(V4))
from predict import certificate, feasible, removal_sets, visible_packet
from budget import bounded_replay, candidate_length, exact_minimum, neighborhood, priority
from score import Evaluator, FIXTURE


POLICIES = ("narrow", "wide", "certificate")
REGIMES = ("twelve_reinsertions", "sixty_arc_reads")
N = 12
CAP = 60


class CountedMatrix:
    def __init__(self, source):
        self.source = source
        self.reads = 0

    def get(self, arc, default):
        self.reads += 1
        return self.source.get(arc, default)


def counted(instance):
    return SimpleNamespace(data=instance.data, depot=instance.depot, cost=CountedMatrix(instance.cost),
                           tours=instance.tours)


def setup(instance, orders):
    measured = counted(instance)
    witnesses = []
    for start in orders:
        packet = visible_packet(measured, start)
        if feasible(packet):
            witnesses.append({"order": start, "length": packet["length"]})
    assert len(witnesses) == 3 and measured.cost.reads == 15
    return witnesses, measured.cost.reads


def decide(instance, packet, witnesses):
    narrow, wide = removal_sets(packet)
    if narrow == wide:
        return "narrow", 0, "identical_sets", None
    measured = counted(instance)
    proof = certificate(packet, measured, witnesses)
    positive = proof["certified_narrow_lock"]
    return ("wide" if positive else "narrow", measured.cost.reads,
            "positive" if positive else "negative", proof)


def curve(instance, start, packet, kept):
    selected = set(start) - set(kept)
    pool = sorted(neighborhood(start, selected), key=lambda t: priority(start, t))
    # Full neighbourhood inspection here is analyst work for exact order averages.
    costs = Counter()
    for tour in pool:
        length, valid = candidate_length(instance, tour)
        cost = min(length, packet["length"]) if valid else packet["length"]
        costs[cost] += 1
    expected = [Fraction(packet["length"])] + [exact_minimum(costs, b)["expected_length"]
                                              for b in range(1, N + 1)]
    return pool, expected


def summarize(rows):
    fields = ("setup_share", "bound_reads", "repair_reads", "charged_reads", "attempts")
    stats = {k: sum(r[k] for r in rows) for k in fields}
    stats["budget_unspent_reads"] = CAP * len(rows) - stats["charged_reads"] if rows[0]["regime"] == REGIMES[1] else None
    return {**stats, "calls": sum(r["status"] in ("positive", "negative") for r in rows),
            "positives": sum(r["status"] == "positive" for r in rows),
            "negatives": sum(r["status"] == "negative" for r in rows),
            "identical_skips": sum(r["status"] == "identical_sets" for r in rows),
            "mean_expected_length": mean(r["expected_length"] for r in rows),
            "mean_hash_length": mean(r["hash_length"] for r in rows)}


def main():
    fixture = json.loads(FIXTURE.read_bytes())
    orders = next(e["starts"] for e in fixture["illustrative_events"] if e["id"] == "E01")
    decisions = json.loads((V4 / "decisions.json").read_bytes())
    archive = json.loads((V4 / "all_starts.json").read_bytes())["starts"]
    prior = {(r["matrix"], r["start"]): r for r in archive}
    evaluator = Evaluator()
    all_rows, traces, sensitivity = [], [], []
    summary = {}
    for matrix, instance in [("base", evaluator.dev), ("db8", evaluator.probe)]:
        group = [d for d in decisions if d["matrix"] == matrix]
        assert len(group) == 10
        witnesses, setup_reads = setup(instance, orders)
        share = Fraction(setup_reads, len(group))
        priced = {k: [] for k in range(N + 1)}
        for d in group:
            start, packet = d["start"], d["packet"]
            assert visible_packet(instance, start) == packet
            chosen, overhead, status, proof = decide(instance, packet, witnesses)
            assert witnesses == d["input_witnesses"]
            assert proof is None or json.loads(json.dumps(proof)) == d["certificate"]
            assert (chosen == "wide") == d["certificate"]["certified_narrow_lock"]
            kept_narrow, kept_wide = removal_sets(packet)
            outcomes = {name: curve(instance, start, packet, kept) for name, kept in
                        (("narrow", kept_narrow), ("wide", kept_wide))}
            previous = prior[matrix, start]
            for name in ("narrow", "wide"):
                assert outcomes[name][1][N] == Fraction(previous[name]["expected_length"])
            for policy in POLICIES:
                gated = policy == "certificate"
                action = chosen if gated else policy
                bound, setup_share = (overhead, share) if gated else (0, Fraction(0))
                pool, expected = outcomes[action]
                for regime in REGIMES:
                    attempts = N if regime == REGIMES[0] else (CAP - setup_share - bound) // 5
                    measured = counted(instance)
                    replay = bounded_replay(measured, start, pool, attempts)
                    assert measured.cost.reads == 5 * attempts
                    charged = setup_share + bound + measured.cost.reads
                    if regime == REGIMES[1]:
                        assert 0 <= CAP - charged < 5
                    assert replay["trace"] == previous[action]["replay"]["trace"][:attempts]
                    row = {"matrix": matrix, "start": start, "regime": regime,
                           "policy": policy, "action": action, "status": status if gated else "fixed",
                           "setup_share": setup_share, "bound_reads": bound, "attempts": attempts,
                           "repair_reads": measured.cost.reads, "charged_reads": charged,
                           "budget_unspent_reads": CAP - charged if regime == REGIMES[1] else None,
                           "expected_length": expected[attempts], "hash_tour": replay["returned"],
                           "hash_length": replay["length"]}
                    all_rows.append(row)
                    traces.append({"matrix": matrix, "start": start, "regime": regime,
                                   "policy": policy, "replay": replay})
            for k in priced:
                # Hypothetical total certificate price in reinsertion equivalents,
                # replacing the bound charge, with the real witness setup retained.
                remaining = N - share / 5 - (k if proof is not None else 0)
                if remaining >= 0:
                    priced[k].append(outcomes[chosen][1][int(remaining)])
        summary[matrix] = {}
        for regime in REGIMES:
            summary[matrix][regime] = {}
            for pol in POLICIES:
                rows = [r for r in all_rows if (r["matrix"], r["regime"], r["policy"]) == (matrix, regime, pol)]
                assert len(rows) == len(group)
                entry = summarize(rows)
                if pol == "certificate":
                    assert (entry["calls"], entry["positives"], entry["negatives"], entry["identical_skips"]) == (6, 2, 4, 4)
                summary[matrix][regime][pol] = entry
        for k, lengths in priced.items():
            valid = len(lengths) == len(group)
            sensitivity.append({"matrix": matrix, "equivalents_per_attempted_certificate": k,
                                "feasible_on_all_starts": valid,
                                "mean_expected_length": mean(lengths) if valid else None})
    for filename, rows in (("cost.csv", all_rows), ("sensitivity.csv", sensitivity)):
        with (ROOT / filename).open("w", newline="", encoding="utf8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    result = {"summary": summary, "per_start": all_rows, "sensitivity": sensitivity, "replays": traces}
    (ROOT / "cost.json").write_bytes((json.dumps(result, indent=2, default=str) + "\n").encode())
    print(json.dumps(summary, default=str))


if __name__ == "__main__":
    main()
