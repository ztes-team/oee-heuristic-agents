"""Validate links in saved records and summarize every directed transfer and source fold."""
import argparse
from pathlib import Path

from experiment import CASES, HERE, read, save, verify_freeze
from audit_controls import grammar_sanity
from meter import verify_trace
from verify_results import load_frozen_input


def analyze(folder):
    verify_freeze()
    results = {"unit": "CPython 3.12 instructions", "sources": {}, "transfers": {}, "grammar_controls": grammar_sanity()}
    for source in CASES:
        training = read(folder / (source + "-source.json"))
        train_record = read(folder / (source + "-training.json.gz"))
        assert train_record["schema"] == training["schema"]
        data, sha = load_frozen_input(CASES[source])
        assert training["input_sha256"] == sha
        def payload(record, abstraction):
            return [e["payload"] for e in record if e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == abstraction]
        assert payload(train_record["record"], "formula") == [data]
        assert payload(train_record["record"], "discover") == ([] if training["schema"] is None else [training["schema"]])
        targets = []
        for target in CASES:
            if source == target:
                continue
            name = source + "_to_" + target
            row = read(folder / (name + ".json"))
            if training["schema"] is None:
                assert row["status"] == "no_source_schema" and row["work"]["T"] is None
                results["transfers"][name] = row
                targets.append(row["work"])
                continue
            tx = read(folder / (name + "-transfer.json.gz"))
            solver = read(folder / (name + "-solver.json.gz"))
            witness = read(folder / (name + "-use.json.gz"))
            data, sha = load_frozen_input(CASES[target])
            maps = tx["maps"]
            assert payload(tx["record"], "formula") == [data] and row["target_sha256"] == sha
            assert payload(tx["record"], "transferred-rule") == [{"source_address": train_record["address"], "schema": train_record["schema"]}]
            assert payload(tx["record"], "instantiate")[0][0] == maps
            assert row["replay"]["replay_errors"] == training["replay"]["replay_errors"] == []
            proof, hit = verify_trace(data, maps, solver["events"])
            assert hit == row["first_direct"] == solver["first_direct"] and proof == solver["check"]
            if hit:
                assert witness["record"][:len(tx["record"])] == tx["record"]
                assert witness["replay_errors"] == [] and witness["use"]["native_event_index"] + 1 == hit["event_index"]
                assert payload(witness["record"], "native-prefix") == [solver["prefix"]]
                assert solver["prefix"][-1] == hit["event"]
            assert row["controls"]["damaged_formula"]["emitted_maps"] == row["controls"]["withheld_schema"]["emitted_maps"] == 0
            work = row["work"]
            assert work["D"] == training["work"]["D"]
            if hit:
                assert work["T"] == work["target_prepare"] + work["target_execution"] + work["admission"] + work["solver_to_first_direct"]
                assert work["D_plus_T"] == work["D"] + work["T"]
            results["transfers"][name] = {"source": source, "target": target, "maps": len(maps), "first_direct": hit,
                "record_source": len(train_record["record"]), "record_target": len(tx["record"]),
                "record_to_witness": len(witness["record"]) if hit else None, "work": work}
            targets.append(work)
        D = training["work"]["D"]
        reached = all(t["T"] is not None for t in targets)
        cost = D + sum(t["T"] for t in targets) if reached else None
        results["sources"][source] = {**training, "targets_with_direct_use": sum(t["T"] is not None for t in targets),
                 "cost_for_three_targets": cost, "amortized_mean_per_target": cost / 3 if reached else None,
                 "native_cost_for_three_targets": training["work"]["native_D"] + sum(t["native_T"] for t in targets) if reached else None}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=HERE / "results")
    args = parser.parse_args()
    save(args.folder / "summary.json", analyze(args.folder))
