"""Freeze inputs, run the prespecified small study, or independently verify its saved traces."""
import argparse
import hashlib
import json
import platform
import random
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GEN = runpy.run_path(str(ROOT / "scripts/ksat_system.py"))
BUDGET = 7200


def encoded(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source_hash(path):
    return digest(path.read_bytes().replace(b"\r\n", b"\n"))


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(encoded(data))


def instance(pigeons, holes, seed):
    variables, clauses = GEN["pigeonhole"](pigeons, holes)
    renamed = variables.copy()
    rng = random.Random(seed)
    rng.shuffle(renamed)

    def translate(lit):
        return renamed[abs(lit)-1] if lit > 0 else -renamed[-lit-1]

    formula = [sorted((translate(lit) for lit in clause), key=abs) for clause in clauses]
    rng.shuffle(formula)
    return {"nvars": len(variables), "clauses": formula}, renamed


def generator_list(pigeons, holes, renamed, forged=False):
    def permutation(swaps):
        images = list(range(1, len(renamed) + 1))
        for i, j in swaps:
            a, b = renamed[i], renamed[j]
            images[a-1], images[b-1] = b, a
        return images

    if forged:
        return [permutation([(0, 1)])]
    rows = [permutation([(i*holes+j, (i+1)*holes+j) for j in range(holes)])
            for i in range(pigeons-1)]
    cols = [permutation([(i*holes+j, i*holes+j+1) for i in range(pigeons)])
            for j in range(holes-1)]
    return rows + cols


def cases():
    for holes in (3, 4):
        for seed in (1, 2):
            for arm in ("B", "R", "G"):
                yield f"h{holes}-s{seed}-{arm}", holes+1, holes, seed, arm
    yield "square-s1-R", 3, 3, 1, "R"
    yield "square-s1-forged", 3, 3, 1, "FORGED"


def input_path(pigeons, holes, seed):
    return HERE / "inputs" / f"p{pigeons}-h{holes}-s{seed}.json"


def freeze():
    if (HERE / "results").exists() or (HERE / "FREEZE.json").exists():
        raise ValueError("Freeze requires a fresh study directory")
    inputs = {}
    for _, p, h, s, _ in cases():
        path = input_path(p, h, s)
        if path not in inputs:
            payload, _ = instance(p, h, s)
            save(path, payload)
            inputs[path] = digest(path.read_bytes())
    code = [HERE/name for name in (
        "PROTOCOL.md", "study.py", "solver.py", "recognizer.py", "checker.py", "analyze.py")]
    code += [ROOT/"scripts/ksat_system.py", ROOT/"examples/ksat/lib.py"]
    save(HERE/"FREEZE.json", {"version": 1, "sha256": {
        path.relative_to(ROOT).as_posix(): source_hash(path) for path in code + list(inputs)
    }, "job_order": [c[0] for c in cases()]})


def verify_freeze():
    freeze_file = HERE/"FREEZE.json"
    manifest = read(freeze_file)
    if manifest["job_order"] != [c[0] for c in cases()]:
        raise ValueError("Job order differs from freeze")
    for name, expected in manifest["sha256"].items():
        if source_hash(ROOT/name) != expected:
            raise ValueError(f"Frozen file changed: {name}")
    return digest(freeze_file.read_bytes())


def blind_recognition(raw):
    with tempfile.TemporaryDirectory() as directory:
        entry = Path(directory)/"recognize.py"
        shutil.copyfile(HERE/"recognizer.py", entry)
        completed = subprocess.run([sys.executable, "-I", str(entry), "--measure"], input=raw, cwd=directory,
                                   capture_output=True, timeout=BUDGET, check=True)
        return json.loads(completed.stdout)


def admit(formula, nvars, permutations):
    domain = list(range(1, nvars+1))
    original = {tuple(sorted(c)) for c in formula}
    records = []
    for number, perm in enumerate(permutations, 1):
        if sorted(perm) != domain or perm == domain:
            raise ValueError(f"P{number}: nontrivial bijection required")
        for i, clause in enumerate(formula, 1):
            image = sorted(perm[x-1] if x > 0 else -perm[-x-1] for x in clause)
            if tuple(image) not in original:
                raise ValueError(f"P{number}: clause {i} {clause} maps to absent clause {image}")
        records.append({"id": number, "permutation": perm, "clauses_checked": len(formula)})
    return records


def execute(job, manifest_hash):
    import checker
    import solver
    name, p, h, s, arm = job
    path = input_path(p, h, s)
    raw = path.read_bytes()
    data = json.loads(raw)
    formula, nv = data["clauses"], data["nvars"]
    begin = time.monotonic()
    metrics, perms, recognition_timing = {}, [], None
    if arm == "R":
        found = blind_recognition(raw)
        perms, metrics = found["permutations"], found["metrics"]
        recognition_timing = found["timing"]
    elif arm in ("G", "FORGED"):
        _, mapping = instance(p, h, s)
        perms = generator_list(p, h, mapping, forged=arm == "FORGED")
    setup = time.monotonic() - begin
    record = {"id": name, "arm": arm, "input": path.relative_to(HERE).as_posix(),
              "input_sha256": digest(raw), "freeze_sha256": manifest_hash,
              "runtime": platform.python_implementation()+" "+platform.python_version(),
              "recognizer": metrics, "recognition_timing": recognition_timing, "setup_wall_s": setup}
    stamp, cpu = time.perf_counter(), time.process_time()
    if arm == "FORGED":
        try:
            admit(formula, nv, perms)
        except ValueError as error:
            record.update(status="REJECTED", proposed=perms, refusal=str(error),
                          admissions=[], events=[])
        else:
            raise AssertionError("anti-control admitted a forged certificate")
        try:
            checker.check_run(formula, nv, perms, [])
        except ValueError as error:
            record["independent_refusal"] = str(error)
        else:
            raise AssertionError("checker accepted a forged certificate")
        return record
    record["admissions"] = admit(formula, nv, perms)
    record["admission_wall_s"] = time.perf_counter()-stamp
    record["admission_cpu_s"] = time.process_time()-cpu
    stamp, cpu = time.perf_counter(), time.process_time()
    record.update(solver.solve(formula, nv, perms, deadline=begin+BUDGET))
    record["solver_wall_s"] = time.perf_counter()-stamp
    record["solver_cpu_s"] = time.process_time()-cpu
    stamp, cpu = time.perf_counter(), time.process_time()
    record["check"] = checker.check_run(formula, nv, perms, record["events"])
    record["check_wall_s"] = time.perf_counter()-stamp
    record["check_cpu_s"] = time.process_time()-cpu
    return record


def verify_result(job, record, manifest_hash):
    import checker
    import solver
    name, p, h, s, arm = job
    raw = input_path(p, h, s).read_bytes()
    data = json.loads(raw)
    formula, nv = data["clauses"], data["nvars"]
    if (record["id"], record["arm"], record["input_sha256"], record["freeze_sha256"]) != (
            name, arm, digest(raw), manifest_hash):
        raise ValueError(f"{name}: record identity differs")
    if arm == "FORGED":
        repeated = execute(job, manifest_hash)
        for key in ("status", "proposed", "refusal", "independent_refusal", "admissions", "events"):
            if repeated[key] != record[key]:
                raise ValueError(f"{name}: changed rejection {key}")
        return
    perms = [a["permutation"] for a in record["admissions"]]
    if arm == "R":
        expected = blind_recognition(raw)
        del expected["timing"]
        if expected != {"permutations": perms, "metrics": record["recognizer"]}:
            raise ValueError(f"{name}: blind recognition differs")
    else:
        _, mapping = instance(p, h, s)
        if perms != (generator_list(p, h, mapping) if arm == "G" else []):
            raise ValueError(f"{name}: incorrect generators for {arm}")
    if admit(formula,nv,perms) != record["admissions"]:
        raise ValueError(f"{name}: admission differs")
    if checker.check_run(formula, nv, perms, record["events"]) != record["check"]:
        raise ValueError(f"{name}: independent verification differs")
    if record["status"] != "LIMIT":
        replay = solver.solve(formula, nv, perms, deadline=time.monotonic()+BUDGET)
        for key, value in replay.items():
            if record[key] != value:
                raise ValueError(f"{name}: native replay differs in {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["freeze", "run", "verify"])
    parser.add_argument("--out", type=Path, default=HERE/"results")
    args = parser.parse_args()
    if args.operation == "freeze":
        freeze()
        return
    frozen = verify_freeze()
    if args.operation == "run":
        args.out.mkdir(parents=True, exist_ok=False)
    for job in cases():
        target = args.out/(job[0]+".json")
        if args.operation == "run":
            row = execute(job, frozen)
            save(target, row)
        else:
            row = read(target)
            verify_result(job, row, frozen)
        print(job[0], row["status"], flush=True)


if __name__ == "__main__":
    main()
