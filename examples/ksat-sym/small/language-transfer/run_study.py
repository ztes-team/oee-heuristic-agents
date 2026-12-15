"""Run or reproduce the source and target phases in fresh CPython processes."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
PREVIOUS = SMALL / "schema-transfer"
sys.path.append(str(PREVIOUS))
import experiment as prior
from experiment import CASES, read, save
from meter import metered, target_solver
from verify_results import load_frozen_input

ARMS = ("discover", "supplied")


def freeze_data():
    prior.verify_freeze()
    files = sorted(HERE.glob("*.py")) + [HERE / "PROTOCOL.md", PREVIOUS / "freeze.json"]
    files.extend(CASES.values())
    hashes = {}
    for path in files:
        raw = path.read_bytes()
        if path.suffix != ".json":
            raw = raw.replace(b"\r\n", b"\n")
        hashes[path.relative_to(SMALL).as_posix()] = hashlib.sha256(raw).hexdigest()
    return {"python": sys.version, "ztes_package_sha256": prior.environment(),
            "design": "four known inputs, two arms, four rotated single-source folds and three held-out targets per fold",
            "sha256": hashes}


def verify_freeze():
    if read(HERE / "freeze.json") != freeze_data():
        raise RuntimeError("Frozen materials or interpreter do not match")


def do_source(arm, case, out):
    import controls
    import machine
    data, digest = load_frozen_input(CASES[case])
    supplied = arm == "supplied"
    given = read(out.parent / "discover" / (case + "-source.json"))["language"] if supplied else None
    machine_state, setup = metered(machine.prepare_source, supplied)
    _, ingest = metered(machine.ingest_source, machine_state, data["clauses"], data["nvars"])
    lang, language_work = metered(machine.induce_language, machine_state, given)
    schema_step, schema_work = None, 0
    if lang["value"] is not None:
        schema_step, schema_work = metered(machine.induce_schema, machine_state)
    trained, export = metered(machine.capture_source, machine_state)
    if (trained["language"] != lang["value"] or trained["language_address"] != lang["address"]
            or trained["schema"] != (schema_step["value"] if schema_step else None)):
        raise ValueError("Source export differs from recorded steps")
    replay = machine.verify_source(trained)
    if bool(replay["language_supplied"]) != supplied:
        raise ValueError("Oracle and discovery sources must differ in how the language was produced")
    diagnostics = controls.source_diagnostics(data["clauses"], data["nvars"], trained["language"])
    base_cost = ingest + language_work + schema_work + export
    row = {"arm": arm, "case": case, "input_sha256": digest, "language": trained["language"],
           "schema": trained["schema"], "language_step": lang["status"],
           "schema_step": schema_step["status"] if schema_step else "unavailable",
           "replay": replay, "offline_diagnostics": diagnostics,
           "work": {"source_setup": setup, "ingest": ingest, "language": language_work,
                    "fit_schema": schema_work, "source_export": export,
                    "source_after_setup": base_cost, "source_cold": setup + base_cost}}
    save(out / (case + "-training.json.gz"), trained)
    save(out / (case + "-source.json"), row)


def do_target(arm, source, target, out):
    import controls
    import machine
    if source == target:
        raise ValueError("Self-transfer is excluded")
    name = source + "_to_" + target
    src = read(out / (source + "-source.json"))
    trained = read(out / (source + "-training.json.gz"))
    data, digest = load_frozen_input(CASES[target])
    row = {"arm": arm, "source": source, "target": target, "input_sha256": digest,
           "source_origin": [trained["language_address"], trained["schema_address"]]}
    source_work = src["work"]
    if trained["schema"] is None:
        row.update(status="no_source_schema", first_direct=None, work={**source_work, "pair_cold": None, "pair_after_setup": None})
        save(out / (name + ".json"), row)
        return
    z0, setup = metered(machine.prepare_target)
    transfer, application = metered(machine.apply_target, z0, data["clauses"], data["nvars"], trained)
    trace = target_solver(data["clauses"], data["nvars"], transfer["maps"])
    hit = trace["first_direct"]
    replay = machine.verify_target(transfer, trained)
    witness = machine.verify_use(transfer, trace) if hit else None
    control = controls.controls(data["clauses"], data["nvars"], trained["language"], trained["schema"])
    prefix = trace["work"]["admission_and_solver_to_first_direct"]
    online = None if prefix is None else application + prefix
    dest = None if online is None else setup + online
    work = {**source_work, "target_setup": setup, "application": application, **trace["work"],
            "target_after_setup": online, "target_cold": dest,
            "pair_after_setup": None if online is None else source_work["source_after_setup"] + online,
            "pair_cold": None if dest is None else source_work["source_cold"] + dest}
    row.update(status="used" if hit else "no_direct_use", first_direct=hit, maps=len(transfer["maps"]),
               replay=replay, work=work, offline_controls=control)
    save(out / (name + "-target.json.gz"), transfer)
    save(out / (name + "-solver.json.gz"), trace)
    save(out / (name + "-witness.json.gz"), witness)
    save(out / (name + ".json"), row)


def worker(task, out, arm, source, target=None):
    args = [sys.executable, "-B", str(HERE / "run_study.py"), task, "--out", str(out),
            "--arm", arm, "--source", source]
    if target is not None:
        args.extend(["--target", target])
    subprocess.run(args, check=True, timeout=7200, env={**os.environ, "PYTHONHASHSEED": "0"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "run", "source", "target", "audit"))
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--source", choices=CASES)
    parser.add_argument("--target", choices=CASES)
    args = parser.parse_args()
    out = args.out.resolve()
    if args.operation == "freeze":
        save(HERE / "freeze.json", freeze_data())
        return
    verify_freeze()
    if args.operation == "source":
        do_source(args.arm, args.source, out)
    elif args.operation == "target":
        do_target(args.arm, args.source, args.target, out)
    elif args.operation == "audit":
        from audit import check_results
        print("Verified", len(check_results(out)["paired_transfers"]), "paired targets")
    else:
        out.mkdir(exist_ok=False)
        for arm in ARMS:
            folder = out / arm
            folder.mkdir()
            for source in CASES:
                worker("source", folder, arm, source)
                for target in CASES:
                    if source != target:
                        worker("target", folder, arm, source, target)
                print(arm, source, "complete", flush=True)
        from audit import check_results
        save(out / "summary.json", check_results(out))


if __name__ == "__main__":
    main()
