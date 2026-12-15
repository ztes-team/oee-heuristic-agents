"""Verify the fixed comparison set and replay the archived ZTES records in a fresh process."""
import argparse
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bridge import HERE, System, MemoryStore, canonical, definition, inputs, link, read, require, verify
from capture import ROOT
from study import COOP, SMALL, name

EXAMPLES = {
    (1,458): ([35,36], [10,10,10,10]),
    (1,1851): ([18,25], [27,27,27,18]),
    (28,40954): ([35,36], [27,27,27,18]),
    (905,82): ([35,36], [12,12,12,23]),
    (905,810): ([35,36], [10,10,10,36]),
    (905,13194): ([35,36], [11,11,11,11]),
}


def check_bounds(job, rows, witness, pair):
    """Rebuild both masks from publications at the same visited set."""
    n = witness["opening"]
    here = rows[n-1]
    inc = rows[n-2]["incumbent"] if n > 1 else [3786, job["start"]]
    require(inc == [witness["U"], witness["tour_U"]], "archived incumbent")
    d = job["model"]["D"]
    cities = range(len(d))
    low = {j:min(d[i][j] for i in cities if i != j) for j in cities}
    published = {}
    for r in rows[:n]:
        if r["mask"] == here["mask"]:
            for j, entries in r["reports"]:
                for c, value in entries:
                    published[c,j] = (value,r["n"],r["k"])
    for c in here["before"]:
        for term in pair["terms"][str(c)]:
            j = term["city"]
            require(published[c,j] == (term["value"],term["pub"],term["producer"]) and
                    low[j] == term["static"] == term["value"] - term["increment"], "archived report")
    a, b = pair["reports"]
    for version in ("old","new"):
        for mask, world in zip(([a,b],[b],[a],[]),pair[version],strict=True):
            bounds = {}
            for c in here["before"]:
                total = here["length"] + d[here["prefix"][-1]][c]
                for j in cities:
                    if j == c or (j and j in here["prefix"]):
                        continue
                    cost, at, _ = published.get((c,j),(low[j],0,None))
                    hidden = any(j == city and (version == "old" or at == opening) for city, opening in mask)
                    total += low[j] if hidden else cost
                bounds[str(c)] = total
            eligible = [c for c in here["before"] if bounds[str(c)] < inc[0]]
            choice = eligible[(here["draw"] * len(eligible)) >> 64] if eligible else None
            require(world == dict(bounds=bounds, eligible=eligible, choice=choice),
                    f"opening {n}: archived {version} bounds or choice")


def check_examples(job, rows):
    if job["arm"] == "P3":
        require([w[-1] for w in rows[0]["worlds"]] == [27,27,27,18], "P3 control")
        return
    if job["arm"] == "RR":
        for (seed, at), (cities, choices) in EXAMPLES.items():
            if seed == job["seed"]:
                row = rows[at-1]
                require([r[0] for r in row["fresh"]] == cities, f"RR {seed} {at} reports")
                # Native order is full, neither, A only, B only.
                require([row["worlds"][i][-1] for i in (1,2,3,0)] == choices, f"RR {seed} {at} choices")
    path = ROOT / "examples/tsp-coop/fresh_mask_runs.jsonl"
    reference, = [r for r in map(json.loads,path.read_bytes().splitlines())
                  if (r["order"],r["seed"]) == (job["arm"],job["seed"])]
    published = [e["opening"] for e in reference["positive_openings"]
                 if e["opening"] <= len(rows) and e["corrected"]]
    require([r["n"] for r in rows if r["joint"]] == published, "published corrected opening IDs")
    path = ROOT / "examples/tsp-coop/fresh_mask_witnesses.jsonl"
    for w in map(json.loads,path.read_bytes().splitlines()):
        if (w["order"],w["seed"]) != (job["arm"],job["seed"]):
            continue
        row = rows[w["opening"]-1]
        for field in ("prefix","length","time","fresh","decision"):
            key = "t" if field == "time" else field
            require(row[field] == w[key], f"archived {key}")
        require(row["before"] == w["raw_candidates"] and row["draw"] == int(w["u64"]) and
                row["k"] == w["constructor"] and row["previous"] == w["previous_close"], "archived context")
        pair, = w["pairs"]
        check_bounds(job, rows, w, pair)
        a,b = pair["reports"]
        for i,mask,item in zip((1,2,3,0),([a,b],[b],[a],[]),pair["new"],strict=True):
            require(row["worlds"][i] == [mask,item["eligible"],item["choice"]], "archived world")


def verify_one(args):
    case, folder, expected = args
    job = inputs(*case)
    key = name(case)
    saved = json.loads((folder / (key + ".json")).read_bytes())
    summary = saved.pop("summary")
    require(saved == {k:v for k,v in expected.items() if k not in ("id", "summary_sha256")},
            f"{key}: inconsistent metadata")
    require(hashlib.sha256(canonical(summary)).hexdigest() == expected["summary_sha256"],
            f"{key}: native summary")
    raw = hashlib.sha256()
    events = []
    with gzip.open(folder/(key+".jsonl.gz"), "rb") as f:
        for line in f:
            raw.update(line)
            events.append(json.loads(line))
    require(raw.hexdigest() == expected["record_sha256"], f"{key}: archive digest")
    require(len(events) == expected["events"] == expected["decisions"]+3 and link(events) == expected["tip"],
            f"{key}: count or final address")
    # Only execute specifications obtained from the local trusted source.
    system = System.from_dict(definition(job))
    store = MemoryStore()
    system.run(store, log=lambda *_:None, plan=[{"phase":1},{"phase":2}])
    require(canonical(list(read(store))) == canonical(events[:3]), f"{key}: initial model differs")
    require(all(e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == "decision"
                for e in events[3:]), f"{key}: event kind")
    rows = [e["payload"] for e in events[3:]]
    digest = hashlib.sha256()
    for row in rows:
        digest.update(canonical(row) + b"\n")
    require(digest.hexdigest() == expected["native_sha256"], f"{key}: native projection")
    if case in SMALL:
        require(sum(row["ops"] for row in rows) == rows[-1]["total"] == job["budget"]
                and rows[-1]["end"], f"{key}: unfinished attempt or wrong budget")
    else:
        require(len(rows) == job["budget"], f"{key}: incomplete prefix")
        if job["arm"] != "P3":
            require(sum(r["joint"] for r in rows) == summary["joint_changes"] and
                    sum(bool(r["worlds"]) for r in rows) == summary["decisions_with_two_fresh"],
                    f"{key}: joint changes or eligibility")
        check_examples(job,rows)
    if job["arm"] != "P3":
        require(summary["invalid"] == 0 and
                sum(cut[1] != "A5" for row in rows for cut in row["cuts"]) == summary["checks"],
                f"{key}: certificate count or invalid native certificate")
    errors = verify(events)
    require(not errors, f"{key}: full replay failed: {errors[:2]}")
    return key,len(rows)


def coverage(manifest):
    jobs = COOP + SMALL
    entries = manifest["records"]
    require(len(entries) == len(jobs) and {m["id"] for m in entries} == {name(j) for j in jobs},
            "missing, duplicated or unexpected comparison")
    return {m["id"]:m for m in entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--workers",type=int,default=2)
    parser.add_argument("--case", help="replay one record, e.g. RR-1-2000")
    args = parser.parse_args()
    index = coverage(json.loads((HERE/"verified.json").read_bytes()))
    jobs = [(j,args.directory,index[name(j)]) for j in COOP + SMALL if not args.case or name(j)==args.case]
    require(jobs,"unknown case")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for key,count in pool.map(verify_one,jobs):
            print(key,count,"full replay OK",flush=True)


if __name__ == "__main__":
    main()
