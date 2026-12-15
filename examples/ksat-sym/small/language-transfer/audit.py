"""Recheck the persisted causal records, stop point, and arithmetic independently of the driver."""
from run_study import ARMS, CASES, PREVIOUS, read, load_frozen_input
from experiment import canonical
from meter import verify_trace
import controls
import machine


def require(test, message):
    if not test:
        raise ValueError(message)


def payloads(record, name):
    return [e["payload"] for e in record if e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == name]


def check_results(path):
    summary = {"unit": "executed CPython 3.12 instructions",
               "synthetic_fixtures": controls.synthetic_fixtures(), "sources": {},
               "transfers": {}, "paired_transfers": {}, "three_targets": {}}
    profiles = {}
    for arm in ARMS:
        folder = path / arm
        for source in CASES:
            src = read(folder / (source + "-source.json"))
            trained = read(folder / (source + "-training.json.gz"))
            formula, sha = load_frozen_input(CASES[source])
            require(src["input_sha256"] == sha and payloads(trained["record"], "formula") == [formula], "source input")
            require(machine.verify_source(trained) == src["replay"], "source replay")
            require(src["language"] == trained["language"] and src["schema"] == trained["schema"], "exported source")
            source_work = src["work"]
            require(source_work["source_cold"] == source_work["source_setup"] + source_work["source_after_setup"]
                    and source_work["source_after_setup"] == sum(source_work[x] for x in ("ingest", "language", "fit_schema", "source_export")),
                    "source cost")
            key = arm + "-" + source
            summary["sources"][key] = src
            fulfilled = []
            for target in CASES:
                if target == source:
                    continue
                pair = source + "_to_" + target
                key2 = arm + "-" + pair
                row = read(folder / (pair + ".json"))
                target_data, sha = load_frozen_input(CASES[target])
                require((row["source"], row["target"], row["input_sha256"]) == (source, target, sha), "held-out input")
                summary["transfers"][key2] = row
                if trained["schema"] is None:
                    require(row["status"] == "no_source_schema" and row["work"]["pair_cold"] is None, "absent source schema")
                    continue
                applied = read(folder / (pair + "-target.json.gz"))
                trace = read(folder / (pair + "-solver.json.gz"))
                witness = read(folder / (pair + "-witness.json.gz"))
                require(machine.verify_target(applied, trained) == row["replay"], "transfer replay")
                require(payloads(applied["record"], "formula") == [target_data], "actual target formula")
                require([a["permutation"] for a in trace["admissions"]] == applied["maps"], "solver map batch")
                proof, first = verify_trace(target_data, applied["maps"], trace["events"])
                require(proof == trace["check"] and first == trace["first_direct"] == row["first_direct"], "proof and stop point")
                profiles[key2] = [applied["maps"], trace["events"]]
                if first:
                    require(machine.verify_use(applied, trace) == witness, "saved extended ZTES witness")
                    require(trace["prefix"][-1] == first["event"] and len(trace["prefix"]) == first["event_index"], "native prefix")
                    work = row["work"]
                    after = work["application"] + work["admission"] + work["solver_to_first_direct"]
                    require(work["solver_to_first_direct"] == trace["solver_event_offsets"][first["event_index"]-1], "instruction boundary")
                    require(work["target_after_setup"] == after and work["target_cold"] == work["target_setup"] + after, "target cost")
                    require(work["pair_cold"] == source_work["source_cold"] + work["target_cold"]
                            and work["pair_after_setup"] == source_work["source_after_setup"] + after, "pair cost")
                    fulfilled.append(work)
                else:
                    require(witness is None and row["work"]["pair_cold"] is None, "unreached direct use")
            sufficient = len(fulfilled) == 3
            cold = source_work["source_cold"] + sum(w["target_cold"] for w in fulfilled) if sufficient else None
            warm = source_work["source_after_setup"] + sum(w["target_after_setup"] for w in fulfilled) if sufficient else None
            summary["three_targets"][key] = {"reached": len(fulfilled), "one_source_plus_three_cold": cold,
                                             "one_source_plus_three_after_setup": warm}
    for source in CASES:
        induced = summary["sources"]["discover-" + source]
        oracle = summary["sources"]["supplied-" + source]
        require(induced["language"] == oracle["language"] and induced["schema"] == oracle["schema"], "matched source programs")
        for target in CASES:
            if source == target:
                continue
            pair = source + "_to_" + target
            one = summary["transfers"]["discover-" + pair]
            two = summary["transfers"]["supplied-" + pair]
            a, b = one["work"], two["work"]
            old = read(PREVIOUS / "results" / (pair + ".json"))
            same = profiles.get("discover-" + pair) == profiles.get("supplied-" + pair) if "discover-" + pair in profiles else None
            prior_same = None
            if "discover-" + pair in profiles:
                old_trace = read(PREVIOUS / "results" / (pair + "-solver.json.gz"))
                prior_same = profiles["discover-" + pair] == [[x["permutation"] for x in old_trace["admissions"]], old_trace["events"]]
            reached = a["pair_cold"] is not None and b["pair_cold"] is not None
            summary["paired_transfers"][pair] = {"same_maps_and_full_native_trace": same, "same_trace_as_previous_schema_study": prior_same,
                        "earlier_fixed_partition_language_cold": old["work"]["D_plus_T"],
                        "language_step_delta": a["language"] - b["language"],
                        "difference_after_setup": a["pair_after_setup"] - b["pair_after_setup"] if reached else None,
                        "difference_with_setup": a["pair_cold"] - b["pair_cold"] if reached else None}
    if (path / "summary.json").is_file():
        require(canonical(summary) == canonical(read(path / "summary.json")), "saved summary")
    return summary
