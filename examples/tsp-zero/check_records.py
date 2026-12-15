"""Check the mixed-source tsp-zero deposit. See results/tsp-zero/README.md."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "results" / "tsp-zero"
RUNS, PAR = "tsp_zero_runs.jsonl", "tsp_zero_parallel.jsonl"
BUDGET = 1_000_000
FIELDS = ("set", "variant", "k", "seed", "width", "budget")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def key(r):
    return tuple(r[f] for f in FIELDS)


def plan():
    main = runpy.run_path(str(HERE / "batch.py"))["jobs"](BUDGET)
    paired = runpy.run_path(str(HERE / "parallel.py"))["jobs"](BUDGET)
    return {RUNS: {key(j) for j in main},
            PAR: {key(dict(j, set="parallel", width=750)) for j in paired}}


def validate(r, optimum):
    """Check the quantities used in zero.py against the curve and provenance totals."""
    k, points = key(r), r["curve"]
    n = r["evals"]
    require(r["optimum"] == optimum and 0 < n <= BUDGET, f"{k} invalid reference or budget")
    require(n == BUDGET or r["best"] == optimum, f"{k} premature stop")
    require(r["first_feasible"] == (points[0][0] if points else None), f"{k} first tour")
    require(r["best"] == (points[-1][1] if points else None), f"{k} last tour")
    prev, length = 0, float("inf")
    for count, value in points:
        require(prev < count <= n and optimum <= value < length, f"{k} improvement curve")
        prev, length = count, value
    gap = (r["best"] - optimum) * 1000 // optimum if points else None
    require(r["gap_permille"] == gap, f"{k} gap")
    if r["variant"] != "VNS":
        require(len(points) <= r["feasible"] <= r["attempts"] and
                bool(points) == bool(r["feasible"]), f"{k} feasible count")
    if r["set"] != "parallel":
        return
    require(r["improvements"] == len(points), f"{k} improvement count")
    if r["variant"] == "A4":
        require(0 <= r["joint_tours"] <= r["built_on_others"] <= len(points), f"{k} provenance")
        for unit in ("G6", "G7"):
            p = r["provenance"][unit]
            require(set(p) == {"own", "other", "joint"} and min(p.values()) >= 0
                    and sum(p.values()) == r["exclusions"][unit], f"{k} {unit} attributions")
    elif r["seed"] <= 3:
        # The first six isolated runs predate the revision of the provenance fields.
        require(r["cross"] == {"G6": 0, "G7": 0} and r["composite"] == 0, f"{k} old isolation")
    else:
        require(r["built_on_others"] == r["joint_tours"] == 0, f"{k} isolation")


def index(lines, expected):
    records = {}
    for line in lines:
        r = json.loads(line)
        k = key(r)
        require(k in expected, f"unexpected run {k}")
        require(k not in records, f"duplicate run {k}")
        records[k] = r
    missing = expected - records.keys()
    if missing:
        raise ValueError(f"missing {len(missing)} runs, e.g. {next(iter(missing))}")
    return records


def cross_check(records):
    """Identical settings in different sets provide internal consistency checks."""
    for k, r in records.items():
        group, variant, copies, seed, width, budget = k
        same = group == "family" and width == 750 and variant in ("A0", "A1", "A3")
        traced = group == "parallel" and variant == "A4"
        single = group == "instance" and variant == "A4" and copies == 1
        if same or traced or single:
            other = records["instance", "A3" if single else variant, copies, seed, width, budget]
            for f in (r.keys() & other.keys()) - {"set", "variant"}:
                require(r[f] == other[f], f"{k} differs from the instance in {f}")


def verify(data=DATA, compare=None):
    manifest = json.loads((data / "manifest.json").read_text(encoding="utf8"))
    family = json.loads((HERE / "family.json").read_text(encoding="utf8"))
    opt = {i["half_width"]: i["reference"]["length"] for i in family["instances"]}
    records, merged, sources = {}, {}, []
    for name, expected in plan().items():
        lines = []
        for origin in ("supplied", "rerun"):
            rel = f"{origin}/{name}"
            info = manifest["files"][rel]
            raw = (data / rel).read_bytes()
            require(hashlib.sha256(raw).hexdigest() == info["sha256"], f"{rel} SHA-256")
            require(len(raw) == info["bytes"], f"{rel} size")
            part = raw.splitlines(keepends=True)
            require(len(part) == info["rows"] and raw.endswith(b"\n"), f"{rel} rows")
            for i, line in enumerate(part, 1):
                lines.append(line)
                sources.append((name, len(lines), origin, i, *key(json.loads(line))))
        rows = index(lines, expected)
        for r in rows.values():
            validate(r, opt[r["width"]])
        if compare:
            # Workers may complete jobs in a different order.
            other = index((compare / name).read_bytes().splitlines(), expected)
            for k in rows:
                require(rows[k] == other[k], f"rerun differs at {k}")
        merged[name] = b"".join(lines)
        records.update(rows)
    cross_check(records)
    with tempfile.TemporaryDirectory() as tmp:
        for name, raw in merged.items():
            (Path(tmp) / name).write_bytes(raw)
        output = subprocess.check_output(
            [sys.executable, "-B", str(ROOT / "scripts" / "zero.py"),
             "--runs", str(Path(tmp) / RUNS), "--parallel", str(Path(tmp) / PAR)], encoding="utf8")
    require(output == (data / "analysis.txt").read_text(encoding="utf8"), "analysis differs")
    return merged, sources


def export(where, merged, sources):
    where.mkdir(parents=True, exist_ok=False)
    for name, raw in merged.items():
        (where / name).write_bytes(raw)
    with (where / "sources.csv").open("w", encoding="utf8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("file", "line", "origin", "source_line", *FIELDS))
        writer.writerows(sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write merged files and sources.csv in a new directory")
    parser.add_argument("--compare", type=Path, help="also compare a pair of completed logs by run key")
    args = parser.parse_args()
    try:
        merged, sources = verify(compare=args.compare)
        if args.out:
            export(args.out, merged, sources)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    print(f"tsp-zero OK: {len(sources)} native records, "
          f"{sum(s[2] == 'supplied' for s in sources)} supplied, "
          f"{sum(s[2] == 'rerun' for s in sources)} rerun. Analysis matches.")
    if args.compare:
        print("Complete logs match by run key.")
