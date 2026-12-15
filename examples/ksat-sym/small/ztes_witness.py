"""Replay one supplied native prefix through checked resolution, orbit and trail events in ZTES.

With the repository's pinned ZTES installed, from this example directory:
    python ztes_witness.py --result results/h3-s1-R.json --event-index 35 --out report.json --record record.json.gz

Input keys are cnf, nvars, perms, events and event_index (zero-based, propagate or conflict).
This checks supplied proof/trace proposals. It does not rerun CDCL or the symmetry recognizer.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import time

import ztes
from ztes.system.system import System
from ztes.substrate.replay import verify
from ztes.substrate.store import MemoryStore, read


HERE = Path(__file__).resolve().parent
PIN = "dc2e6e058575aef7392612a7d8803b57402155ca"
PACKAGE_HASH = "b0d94e4fc74023219e6bbbbd15e24dd0c98809b57360c90a40257ea1d30441bc"


def package_digest():
    root = Path(ztes.__file__).resolve().parent
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*.py"), key=lambda p: p.relative_to(root).as_posix()):
        contents = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(path.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(contents).digest())
    return digest.hexdigest()


def definition(cnf, nvars, perms, events, event_index):
    if not 0 <= event_index < len(events):
        raise ValueError("native event index outside trace")
    prefix = events[:event_index + 1]
    if prefix[-1]["type"] not in ("propagate", "conflict"):
        raise ValueError("select a direct propagation or conflict")
    if not any(e["type"] == "orbit" and e["id"] == prefix[-1]["clause"] for e in prefix[:-1]):
        raise ValueError("the selected direct reason is not an orbit clause")
    specs = {}

    def spec(name, inputs, proposal, test):
        specs[name + "/ontology.v1"] = {"inputs": {"context": inputs}, "returns": "json",
                                        "body": {"result": proposal}}
        specs[name + "/criterion.v1"] = {"inputs": {"context": inputs, "candidate": {"name": "w", "type": "json"}},
                                         "body": {"result": test}}

    spec("symmetry", ["mc"],
         '{"id": mc + 1, "images": PERMS[mc]} if mc < len(PERMS) else None',
         "mc < len(PERMS) and valid_map(CNF, NVARS, mc, w)")
    spec("step", ["steps", "maps"],
         "PREFIX[len(steps)] if len(maps) == len(PERMS) and len(steps) < len(PREFIX) else None",
         "len(maps) == len(PERMS) and len(steps) < len(PREFIX) and valid_step(CNF, NVARS, steps, maps, w)")
    spec("use", ["uc", "steps"],
         "use_witness(steps, TARGET) if uc == 0 else None",
         "uc == 0 and valid_use(steps, TARGET, w)")
    return {
        "system": "ksat-sym-orbit-use", "abstractions": ["symmetry", "step", "use"],
        "constants": {"CNF": cnf, "NVARS": nvars, "PERMS": perms, "PREFIX": prefix, "TARGET": event_index},
        "library": (HERE / "ztes" / "rules.py").read_text(encoding="utf-8"),
        "bindings": {"mc": {"from": "symmetry", "select": "count"},
                     "uc": {"from": "use", "select": "count"},
                     "maps": {"from": "symmetry", "select": "all", "type": "json"},
                     "steps": {"from": "step", "select": "all", "type": "json"}},
        "specifications": specs,
    }


def bridge(cnf, nvars, perms, events, event_index):
    if package_digest() != PACKAGE_HASH:
        raise ValueError(f"ZTES package differs from pinned upstream {PIN}")
    system = System.from_dict(definition(cnf, nvars, perms, events, event_index))
    problems = system.check(log=lambda *_: None)
    if problems:
        raise ValueError(f"invalid ZTES system: {problems}")
    store = MemoryStore()
    started = time.perf_counter()
    system.run(store, log=lambda *_: None)
    record = list(read(store))
    executed = time.perf_counter()
    errors = verify(record)
    replayed = time.perf_counter()
    if errors:
        raise ValueError(f"ZTES full replay failed: {errors}")
    domain = {name: [] for name in ("symmetry", "step", "use")}
    for entry in record:
        coord = entry["coord"]
        if coord["kind"] == "exec" and coord["abstraction"] in domain:
            domain[coord["abstraction"]].append(entry["payload"])
    if len(domain["symmetry"]) != len(perms) or domain["step"] != events[:event_index + 1] or len(domain["use"]) != 1:
        raise ValueError(f"ZTES did not admit the entire witness: maps={len(domain['symmetry'])}, "
                         f"steps={len(domain['step'])}, uses={len(domain['use'])}")
    return {"ztes_pinned_commit": PIN, "ztes_package_sha256": PACKAGE_HASH,
            "scope": "Checked supplied native prefix to its selected direct orbit use; native search was external.",
            "maps_admitted": len(domain["symmetry"]), "native_steps_admitted": len(domain["step"]),
            "record_events": len(record), "full_replay_errors": errors, "use": domain["use"][0], "record": record,
            "execution_wall_s": executed - started, "replay_wall_s": replayed - executed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path, help="standalone witness input")
    group.add_argument("--result", type=Path, help="native run result from this small experiment")
    parser.add_argument("--event-index", type=int, help="zero-based index in the native run")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--record", type=Path, help="optional complete ZTES record in compressed JSON")
    args = parser.parse_args()
    if args.result:
        if args.event_index is None:
            parser.error("--result needs --event-index")
        native_bytes = args.result.read_bytes()
        native = json.loads(native_bytes)
        formula_bytes = (HERE / native["input"]).read_bytes()
        if hashlib.sha256(formula_bytes).hexdigest() != native["input_sha256"]:
            raise ValueError("input differs from the native run's digest")
        formula = json.loads(formula_bytes)
        result = bridge(formula["clauses"], formula["nvars"], [p["permutation"] for p in native["admissions"]],
                        native["events"], args.event_index)
        result.update(native_run=native["id"], native_result_sha256=hashlib.sha256(native_bytes).hexdigest(),
                      cnf_sha256=native["input_sha256"])
    else:
        result = bridge(**json.loads(args.input.read_text(encoding="utf-8")))
    record = json.dumps(result.pop("record"), sort_keys=True, separators=(",", ":")).encode("utf-8")
    result["record_canonical_sha256"] = hashlib.sha256(record).hexdigest()
    if args.record:
        with args.record.open("xb") as out:
            out.write(gzip.compress(record, mtime=0))
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
