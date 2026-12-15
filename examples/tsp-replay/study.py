"""Reproducible comparisons for the bounded routing checks of Section 5.6."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from capture import generate, inputs, require
from bridge import run

ARMS = ("Z0","Z1-W","Z1","Z2","Z3","Z4a","Z4b","Z4","Z5")
COOP = [("RR",1,2000,750),("PR",1,2000,750),("RR",905,13194,750),("RR",28,40954,750),("P3",0,1,750)]
SMALL = [(a,s,20000,w) for w in (250,750) for s in (1,2,3) for a in ARMS]


def name(case):
    a,seed,budget,w = case
    label = f"{a}-{seed}-{budget}"
    return label if a in ("RR","PR","P3") else f"w{w}-{label}"


def compare_case(args):
    case,folder = args
    job = inputs(*case)
    root = folder / name(case)
    with TemporaryDirectory() as tmp:
        src = Path(tmp)/"native.gz"
        meta = generate(job, src)
        result = run(job, src, root.with_suffix(".jsonl.gz"))
        require(result["native_sha256"] == meta["native_sha256"], "trace changed")
        summary = meta["summary"]
        require(result["decisions"] == summary.get("decisions",summary.get("openings")), "decision count")
        result["summary"] = summary
        with root.with_suffix(".json").open("x", encoding="utf8") as out:
            json.dump(result,out,ensure_ascii=False,sort_keys=True,indent=1)
            out.write("\n")
    return name(case),result["decisions"],result["record_sha256"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study",choices=["anomaly","coop","all"])
    p.add_argument("directory",type=Path)
    p.add_argument("--workers",type=int,default=2)
    args = p.parse_args()
    args.directory.mkdir(exist_ok=True, parents=True)
    jobs = {"anomaly": SMALL, "coop": COOP, "all": COOP+SMALL}[args.study]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(compare_case, [(j,args.directory) for j in jobs]):
            print(*result,flush=True)


if __name__ == "__main__":
    main()
