"""Rotating single-source transfer with a 2 x 2 grammar/policy intervention."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
sys.path.append(str(SMALL / "language-transfer"))
import run_study as previous
from experiment import read, save, canonical
from meter import metered, target_solver
from verify_results import load_frozen_input
import runtime

CASES = previous.CASES
STAGES = runtime.STAGES
# True means a boundary delivers a previously learned artifact. Admission is still charged.
ARMS = {"learn_both": (False, False), "given_grammar": (True, False),
        "given_policy": (False, True), "given_both": (True, True)}


def manifest():
    previous.verify_freeze()
    files = list(HERE.glob("*.py")) + [HERE / "PROTOCOL.md", SMALL / "language-transfer" / "freeze.json"] + list(CASES.values())
    hashes = {}
    for f in sorted(files):
        raw = f.read_bytes()
        if f.suffix in (".md", ".py"):
            raw = raw.replace(b"\r\n", b"\n")
        hashes[f.relative_to(SMALL).as_posix()] = hashlib.sha256(raw).hexdigest()
    return {"python": sys.version, "ztes": previous.prior.environment(), "sha256": hashes}


def source(folder, arm, case):
    formula, sha = load_frozen_input(CASES[case])
    g, p = ARMS[arm]
    reference = read(folder.parent / "learn_both" / (case + "-source.json"))["objects"] if g or p else {}
    z0, setup = metered(runtime.prepare_source, g, p)
    _, ingest = metered(runtime.ingest_source, z0, formula["clauses"], formula["nvars"])
    work = {"source_setup": setup, "source_ingest": ingest}
    status = {}
    for stage in STAGES:
        if any(v != "admitted" for v in status.values()):
            status[stage] = "unavailable"
            work[stage] = 0
            continue
        given = reference[stage] if ((stage == "grammar" and g) or (stage == "policy" and p)) else None
        outcome, work[stage] = metered(runtime.step, z0, stage, given)
        status[stage] = outcome["status"]
    trained, work["source_export"] = metered(runtime.capture_source, z0)
    verified = runtime.verify_source(trained)
    if (bool(verified["grammar_supplied"]), bool(verified["policy_supplied"])) != ARMS[arm]:
        raise ValueError("Incorrect source intervention")
    work["source_online"] = ingest + sum(work[s] for s in STAGES) + work["source_export"]
    work["source_cold"] = setup + work["source_online"]
    save(folder / (case + "-training.json.gz"), trained)
    save(folder / (case + "-source.json"), {"arm": arm, "source": case, "input_sha256": sha, "statuses": status,
            "objects": {s: trained[s] for s in STAGES}, "verified": verified, "work": work})


def target(folder, arm, src, dst):
    if src == dst:
        raise ValueError("Source and target must differ")
    key = src + "_to_" + dst
    s = read(folder / (src + "-source.json"))
    formula, sha = load_frozen_input(CASES[dst])
    result = {"source": src, "target": dst, "arm": arm, "target_sha256": sha, "source_sha256": s["input_sha256"]}
    costs = {**s["work"], "pair_online": None, "pair_cold": None}
    if s["objects"]["schema"] is None:
        save(folder / (key + ".json"), {**result, "status": "no_source_schema", "work": costs, "first_direct": None})
        return
    train = read(folder / (src + "-training.json.gz"))
    z0, setup = metered(runtime.prepare_target)
    transfer, use = metered(runtime.apply_target, z0, formula["clauses"], formula["nvars"], train)
    trace = target_solver(formula["clauses"], formula["nvars"], transfer["maps"])
    replay = runtime.verify_target(transfer, train)
    witness = runtime.verify_use(transfer, trace)
    spent = trace["work"]["admission_and_solver_to_first_direct"]
    costs.update(target_setup=setup, application=use, **trace["work"])
    if spent is not None:
        costs["target_online"] = use + spent
        costs["target_cold"] = setup + costs["target_online"]
        costs["pair_online"] = costs["source_online"] + costs["target_online"]
        costs["pair_cold"] = costs["source_cold"] + costs["target_cold"]
    save(folder / (key + "-target.json.gz"), transfer)
    save(folder / (key + "-solver.json.gz"), trace)
    save(folder / (key + "-witness.json.gz"), witness)
    save(folder / (key + ".json"), {**result, "status": "used" if witness else "no_direct_use",
         "first_direct": trace["first_direct"], "verified": replay, "maps": len(transfer["maps"]), "work": costs})


def worker(job):
    subprocess.run([sys.executable, "-B", str(HERE / "study_meta.py"), *job], check=True, timeout=7200,
                   env={**os.environ, "PYTHONHASHSEED": "0"})


def series(out, jobs):
    out.mkdir(exist_ok=False)
    for arm in ARMS:
        (out / arm).mkdir()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for arms in (["learn_both"], ["given_grammar", "given_policy", "given_both"]):
            tasks = [["source", "--arm", a, "--source", s, "--out", str(out / a)] for a in arms for s in CASES]
            list(pool.map(worker, tasks))
            print("Sources recorded:", ", ".join(arms), flush=True)
            tasks = [["target", "--arm", a, "--source", s, "--target", t, "--out", str(out / a)]
                     for a in arms for s in CASES for t in CASES if t != s]
            list(pool.map(worker, tasks))
            print("Targets recorded:", ", ".join(arms), flush=True)
    from assessment import analyze
    save(out / "summary.json", analyze(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=["freeze", "run", "audit", "source", "target"])
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--source", choices=CASES)
    parser.add_argument("--target", choices=CASES)
    args = parser.parse_args()
    if args.op == "freeze":
        save(HERE / "freeze.json", manifest())
        return
    if manifest() != read(HERE / "freeze.json"):
        raise ValueError("A frozen dependency differs")
    out = args.out.resolve()
    if args.op == "source":
        source(out, args.arm, args.source)
    elif args.op == "target":
        target(out, args.arm, args.source, args.target)
    elif args.op == "audit":
        from assessment import analyze
        if canonical(analyze(out)) != canonical(read(out / "summary.json")):
            raise ValueError("Saved summary differs")
        print("Audit passed.")
    else:
        series(out, args.jobs)


if __name__ == "__main__":
    main()
