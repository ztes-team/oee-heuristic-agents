"""Generate and replay a decision stream on the public ZTES substrate."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

from capture import canonical, inputs, require

from ztes.system.system import System
from ztes.substrate.store import MemoryStore, read
from ztes.substrate.replay import verify
from ztes.substrate.events import link

HERE = Path(__file__).resolve().parent


def definition(job):
    kind = "cooperative" if job["study"] == "coop" else "anomaly"
    if job["arm"] == "P3":
        kind = "control"
    bindings = {"count": {"from": "decision", "select": "count"},
                "recent": {"from": "decision", "select": "all", "window": 3, "type": "json", "frozen": True}}
    if kind == "cooperative":
        value = '[x["n"], x["reports"], x["memory"]]'
    else:
        value = 'x["memory"]'
    bindings["book"] = {"from": "decision", "select": "map", "type": "json",
                        "where": 'x["serial"] > 0', "key": '[x["mask"], x["serial"]]', "value": value}
    modules = ("common", kind)
    if kind == "control":
        modules = ("common","cooperative",kind)
        del bindings["book"]
    library = "\n".join((HERE / (s + ".py")).read_text(encoding="utf8") for s in modules)
    args = 'JOB, STATS, recent, book, count'
    if kind == "control":
        args = "JOB, STATS, recent, {}, count"
    if kind == "anomaly":
        args += ', past'
        bindings["past"] = {"from": "decision", "select": "map", "type": "json",
                            "where": 'x["end"] != ""', "key": 'x["attempt"]',
                            "value": '[x["prefix"] + ([] if x["choice"] is None else [x["choice"]]), x["end"]]'}
    name = "coop" if kind == "cooperative" else kind
    return {"system": "tsp-" + kind, "abstractions": ["decision"], "admission_limit": job["budget"] + 1,
            "library": library, "constants": {"JOB": job}, "derived": {"STATS": 'precompute(JOB["model"])'},
            "bindings": bindings,
            "specifications": {
                "decision/ontology.v1": {"inputs": {"context": list(bindings)}, "returns": "json",
                                         "body": {"result": f"{kind}({args})"}},
                "decision/criterion.v1": {"inputs": {"context": list(bindings),
                                                      "candidate": {"name": "w", "type": "json"}},
                                          "body": {"result": f"valid_{name}({args}, w)"}}}}


def execute(job):
    system = System.from_dict(definition(job))
    issues = system.check(log=lambda *_: None)
    require(not issues, f"ZTES model issues: {issues}")
    store = MemoryStore()
    system.run(store, log=lambda *_: None)
    return read(store)


def compare(record, source):
    """Read the native output only after ZTES has finished constructing its own record."""
    digest = hashlib.sha256()
    with gzip.open(source, 'rb') as native:
        for i, e in enumerate(record[3:], 1):
            row = native.readline()
            require(row, f"native ended before decision {i}")
            digest.update(row)
            if canonical(e["payload"]) + b"\n" != row:
                expected = json.loads(row)
                diff = {k: (expected.get(k), e["payload"].get(k)) for k in set(expected) | set(e["payload"])
                        if canonical(expected.get(k)) != canonical(e["payload"].get(k))}
                raise ValueError(f"decision {i} (native, ZTES): {str(diff)[:1800]}")
        require(not native.readline(), f"ZTES stopped after {len(record)-3} decisions")
    return digest.hexdigest()


def write_record(record, dest):
    digest = hashlib.sha256()
    with dest.open("xb") as out, gzip.GzipFile(fileobj=out, filename="", mode="wb", mtime=0, compresslevel=6) as gz:
        for e in record:
            line = canonical(e) + b"\n"
            gz.write(line)
            digest.update(line)
    return digest.hexdigest()


def run(job, native, dest):
    record = execute(job)
    source = compare(record, native)
    print("matched", len(record)-3, source, file=sys.stderr, flush=True)
    errors = verify(record)
    require(not errors, f"full replay failed: {errors[:2]}")
    return {"events": len(record), "decisions": len(record)-3, "tip": link(record),
            "native_sha256": source, "record_sha256": write_record(record, dest)}


if __name__ == "__main__":
    arm, seed, budget, src, target = sys.argv[1:]
    print(json.dumps(run(inputs(arm, int(seed), int(budget)), Path(src), Path(target))))
