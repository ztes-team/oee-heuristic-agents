"""Run each source and each held-out transfer in a fresh CPython 3.12 process."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
OLD = SMALL / "recognizer-comparison"
CASES = {f"h{h}-s{s}": SMALL / "inputs" / f"p{h+1}-h{h}-s{s}.json"
         for h in (3, 4) for s in (1, 2)}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def save(path, data):
    with path.open("xb") as out:
        out.write(gzip.compress(canonical(data), mtime=0) if path.name.endswith(".gz")
                  else json.dumps(data, indent=2, ensure_ascii=False).encode() + b"\n")


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.name.endswith(".gz") else raw)


def fingerprints():
    paths = sorted(HERE.glob("*.py")) + [HERE / "PROTOCOL.md", OLD / "freeze.json", SMALL / "FREEZE.json"]
    paths += sorted((HERE / "ztes").rglob("*.py")) + list(CASES.values())
    paths += [SMALL / "ztes_witness.py", SMALL / "ztes" / "rules.py", SMALL.parents[1] / "ksat" / "lib.py"]
    return {p.relative_to(SMALL.parents[1]).as_posix():
            hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n") if p.suffix in (".py", ".md")
                           else p.read_bytes()).hexdigest() for p in paths}


def environment():
    sys.path.insert(0, str(SMALL))
    from ztes_witness import package_digest, PACKAGE_HASH
    if package_digest() != PACKAGE_HASH:
        raise RuntimeError("Set PYTHONPATH to the original pinned ZTES source tree from the small study.")
    from meter import _check_runtime
    from verify_results import verify_fingerprints
    _check_runtime()
    verify_fingerprints()
    return PACKAGE_HASH


def verify_freeze():
    fixed = read(HERE / "freeze.json")
    if fixed["sha256"] != fingerprints() or fixed["ztes_package_sha256"] != environment():
        raise ValueError("experiment differs from the frozen sources or pinned ZTES")
    return fixed


def source_run(case, out):
    import induction
    import runtime_ztes as rt
    from meter import metered
    from verify_results import load_frozen_input
    data, sha = load_frozen_input(CASES[case])
    args = (data["clauses"], data["nvars"])
    prepared, setup = metered(rt.prepare_training)
    trained, execution = metered(rt.run_training, prepared, *args)
    if trained["schema"] is None:
        from ztes.substrate.replay import verify
        errors = verify(trained["record"])
        if errors or trained["address"] is not None:
            raise ValueError("Invalid no-rule training record")
        replay = {"replay_errors": [], "source_address": None, "record_events": len(trained["record"])}
    else:
        replay = rt.verify_training(trained)
    rule, native_learn = metered(induction.learn, *args)
    matches, native_fits = metered(induction.fits, *args, rule)
    if trained["schema"] != rule or matches != (rule is not None):
        raise ValueError("source rule differs from the executable learner or fails its source")
    save(out / (case + "-training.json.gz"), trained)
    save(out / (case + "-source.json"), {
        "source": case, "input_sha256": sha, "schema": rule, "schema_sha256": hashlib.sha256(canonical(rule)).hexdigest(),
        "source_address": trained["address"], "replay": replay,
        "work": {"prepare": setup, "source_execution": execution, "D": setup + execution,
                 "native_learn": native_learn, "native_check": native_fits, "native_D": native_learn + native_fits}})


def transfer_run(source, target, out):
    if source == target:
        raise ValueError("an input cannot be its own held-out target")
    import induction
    import runtime_ztes as rt
    from audit_controls import controls
    from meter import metered, target_solver
    from verify_results import load_frozen_input
    src = read(out / (source + "-source.json"))
    trained = read(out / (source + "-training.json.gz"))
    data, sha = load_frozen_input(CASES[target])
    if trained["schema"] is None:
        save(out / (source + "_to_" + target + ".json"), {
            "source": source, "target": target, "target_sha256": sha, "status": "no_source_schema",
            "work": {"D": src["work"]["D"], "T": None, "D_plus_T": None}})
        return
    args = (data["clauses"], data["nvars"])
    prepared, setup = metered(rt.prepare_transfer)
    transfer, execution = metered(rt.run_transfer, prepared, *args, trained)
    solve = target_solver(*args, transfer["maps"])
    replay = rt.verify_transfer(transfer, trained)
    witness = rt.verify_use(transfer, solve) if solve["first_direct"] else None
    native, apply_work = metered(induction.apply_schema, *args, trained["schema"])
    if native[0] != transfer["maps"]:
        raise ValueError("native and ZTES application disagree")
    counter = controls(trained["schema"], *args)
    name = source + "_to_" + target
    for label, value in (("transfer", transfer), ("solver", solve), ("use", witness)):
        save(out / (name + "-" + label + ".json.gz"), value)
    prefix = solve["work"]["admission_and_solver_to_first_direct"]
    warm = setup + execution + prefix if prefix is not None else None
    native_warm = apply_work + prefix if prefix is not None else None
    generic = read(OLD / "results" / (target + "-R.json"))
    known = read(OLD / "results" / (target + "-S.json"))
    for previous in (generic, known):
        if previous["input_sha256"] != sha:
            raise ValueError("baseline input mismatch")
    save(out / (name + ".json"), {
        "source": source, "target": target, "target_sha256": sha, "schema_sha256": src["schema_sha256"],
        "source_address": trained["address"], "maps": len(transfer["maps"]), "replay": replay,
        "first_direct": solve["first_direct"], "ztes_use_verified": witness is not None,
        "controls": counter, "work": {**src["work"], "target_prepare": setup, "target_execution": execution,
            **solve["work"], "T": warm, "D_plus_T": src["work"]["D"] + warm if warm is not None else None,
            "native_apply": apply_work, "native_T": native_warm,
            "native_D_plus_T": src["work"]["native_D"] + native_warm if native_warm is not None else None,
            "archived_native_R": generic["work"]["total_to_first_direct"],
            "archived_native_S": known["work"]["total_to_first_direct"]}})


def subrun(arglist):
    subprocess.run([sys.executable, "-B", str(HERE / "experiment.py"), *arglist], check=True, timeout=7200,
                   env={**os.environ, "PYTHONHASHSEED": "0"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["freeze", "run", "source", "transfer"])
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--source", choices=CASES)
    parser.add_argument("--target", choices=CASES)
    opt = parser.parse_args()
    if opt.operation == "freeze":
        save(HERE / "freeze.json", {"interpreter": sys.version, "ztes_package_sha256": environment(),
             "design": "one training input, three held-out targets, rotating all four; previous R/S results known",
             "sha256": fingerprints()})
        return
    verify_freeze()
    if opt.operation == "source":
        source_run(opt.source, opt.out)
    elif opt.operation == "transfer":
        transfer_run(opt.source, opt.target, opt.out)
    else:
        opt.out.mkdir(exist_ok=False)
        for source in CASES:
            subrun(["source", "--source", source, "--out", str(opt.out.resolve())])
            print("learned", source, flush=True)
            for target in CASES:
                if target != source:
                    subrun(["transfer", "--source", source, "--target", target, "--out", str(opt.out.resolve())])
                    print(source, "->", target, flush=True)


if __name__ == "__main__":
    main()
