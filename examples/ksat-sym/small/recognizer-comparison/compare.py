"""Meter the two recognizers through the first direct use of a clause image (CPython 3.12)."""
import argparse
import dis
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SMALL = HERE.parent
sys.path.insert(0, str(SMALL))
import checker
import recognizer
import solver
import study
import php_schema


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def append_sites(function, expression):
    """Offsets just after the append CALL, before its return value is discarded."""
    lines, start = inspect.getsourcelines(function)
    sites = {}
    for instruction in dis.get_instructions(function):
        line = instruction.positions.lineno
        if instruction.opname != "POP_TOP" or line is None:
            continue
        code_line = lines[line - start].strip()
        if code_line.startswith(expression):
            sites[instruction.offset] = code_line.split('"')[3] if expression == "events.append(" else expression
    if not sites:
        raise RuntimeError(f"Cannot find {expression} in {function.__name__}")
    return sites


def measure(function, args, markers, kwargs=None):
    """Count instruction events in the call tree. Observer/harness is outside the count."""
    count = 0
    points = []
    tool = 3
    monitor = sys.monitoring
    def observe(code, offset):
        nonlocal count
        if code is measure.__code__:
            return
        if code is markers[0] and offset in markers[1]:
            points.append((markers[1][offset], count))
        count += 1

    kwargs = {} if kwargs is None else kwargs
    monitor.use_tool_id(tool, "php-first-use")
    try:
        monitor.register_callback(tool, monitor.events.INSTRUCTION, observe)
        monitor.set_events(tool, monitor.events.INSTRUCTION)
        output = function(*args, **kwargs)
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.INSTRUCTION, None)
        monitor.free_tool_id(tool)
    return output, count, points


def measure_case(holes, seed, arm):
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12):
        raise RuntimeError("The fixed opcode meter requires CPython 3.12")
    if os.environ.get("PYTHONHASHSEED") != "0" or sys.flags.optimize:
        raise RuntimeError("Use the run command, with assertions enabled and PYTHONHASHSEED=0")
    path = SMALL / "inputs" / f"p{holes+1}-h{holes}-s{seed}.json"
    payload = read(path)
    clauses, nvars = payload["clauses"], payload["nvars"]
    recog = recognizer.recognize if arm == "R" else php_schema.recognize
    record_witness = recognizer._Search.run if arm == "R" else php_schema.recognize
    (perms, metrics), recognition, witnesses = measure(
        recog, (clauses, nvars), (record_witness.__code__, append_sites(record_witness, "found.append(")))
    admissions, admission, admission_points = measure(
        study.admit, (clauses, nvars, perms), (study.admit.__code__, append_sites(study.admit, "records.append(")))
    trace, solver_ops, log = measure(
        solver.solve, (clauses, nvars, perms), (solver.solve.__code__, append_sites(solver.solve, "events.append(")))
    if len(witnesses) != len(perms) or len(admission_points) != len(perms):
        raise AssertionError("Witness checkpoints and admissions differ")
    events = trace["events"]
    if [kind for kind, _ in log] != [e["type"] for e in events[:-1]] or events[-1]["type"] != "verdict":
        raise AssertionError("Meter missed an event boundary")
    checked = checker.check_run(clauses, nvars, perms, events)
    first = checked["first_direct_use"]
    orbit = next((ops for kind, ops in log if kind == "orbit"), None)
    pid = first["perm_id"] - 1 if first else None
    prefix = log[first["event_index"] - 1][1] if first else None
    work = {
        "recognition": recognition,
        "to_first_candidate_verified": witnesses[0][1] if witnesses else None,
        "to_used_candidate_verified": witnesses[pid][1] if first else None,
        "to_used_admission": recognition + admission_points[pid][1] if first else None,
        "admission": admission, "solver_to_first_orbit": orbit,
        "solver_to_used_image": log[first["orbit_event_index"] - 1][1] if first else None,
        "solver_to_first_direct": prefix, "solver_to_verdict": solver_ops,
        "total_to_first_direct": recognition + admission + prefix if first else None,
    }
    return {"id": f"h{holes}-s{seed}-{arm}", "arm": arm,
            "input": path.relative_to(SMALL).as_posix(),
            "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "runtime": sys.version, "python_hash_seed": 0,
            "freeze_sha256": hashlib.sha256((HERE / "freeze.json").read_bytes()).hexdigest(),
            "recognizer": metrics, "admissions": admissions, **trace, "check": checked, "work": work,
            "recognizer_verified_offsets": [ops for _, ops in witnesses],
            "admission_offsets": [ops for _, ops in admission_points],
            "solver_event_offsets": [ops for _, ops in log]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("run", "case"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--holes", type=int, choices=(3, 4))
    parser.add_argument("--seed", type=int, choices=(1, 2))
    parser.add_argument("--arm", choices=("R", "S"))
    args = parser.parse_args()
    import verify_results
    verify_results.verify_fingerprints()
    if args.operation == "case":
        row = measure_case(args.holes, args.seed, args.arm)
        save(args.out / (row["id"] + ".json"), row)
        return
    args.out.mkdir(exist_ok=False)
    for holes in (3, 4):
        for seed in (1, 2):
            for arm in ("R", "S"):
                subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "case",
                                "--out", str(args.out.resolve()), "--holes", str(holes),
                                "--seed", str(seed), "--arm", arm],
                               check=True, timeout=7200, env={**os.environ, "PYTHONHASHSEED": "0"})
                print(f"h{holes}-s{seed}-{arm}", flush=True)


if __name__ == "__main__":
    main()
