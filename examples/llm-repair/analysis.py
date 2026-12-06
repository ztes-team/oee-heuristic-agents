"""Every table of the study of llm-organize, regenerated from the records of the runs.

    ZTES=../ztes-minimal python examples/llm-repair/analysis.py ROOT [--out DIR]

ROOT holds the rounds as the runs left them: organize-1 (files <run>.result.json and <run>.record.jsonl),
organize-2, organize-3, deepseek-1, deepseek-2, deepseek-3, series-1 and r6 (one directory per run with
result.json and record.jsonl), and the probes where/<arm>/*.json (and where-cloud/where/<arm>), cons/<arm>/*.json.
Writes runs.csv (one row per run), arms.md (by round, instance and arm), probes.md (the probes of
"where" and of the consensus of parallel calls). The proved optima are read from the results and the
instance files, by this script only, never by a specification.
"""
import argparse
import csv
import glob
import json
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZTES = Path(os.environ.get("ZTES", HERE.parents[2] / "ztes-minimal")).resolve()   # a checkout of ZTES Minimal
sys.path.insert(0, str(ZTES / "examples" / "llm-organize"))
import lib  # noqa: E402

ROUNDS = ["organize-1", "organize-2", "organize-3", "deepseek-1", "deepseek-2", "deepseek-3", "r6", "series-1"]
MODEL = {"organize": "gpt-6.2-astra", "r6": "random sets"}


def parse_name(rnd, name):
    """(instance, arm, model, repetition) from the name of a run."""
    p = name.split("-")
    if rnd == "r6":                                   # n40-R6-1, s6-R6-1, s13-R6-1
        inst = {"n40": "n40-s2", "s6": "n30-s6", "s13": "n30-s13"}[p[0]]
        return inst, "R6", "random sets", p[-1]
    inst = p[0] + "-" + p[1]
    arm = p[2]
    if arm == "R6":
        return inst, arm, "random sets", p[-1]
    if rnd.startswith("deepseek") or rnd == "series-1":
        return inst, arm, "deepseek-v4-" + p[3], p[-1]
    return inst, arm, "none" if arm == "Z" else "gpt-6.2-astra", p[-1]


def runs(root):
    for rnd in ROUNDS:
        base = root / rnd
        if not base.exists():
            continue
        if rnd == "organize-1":
            pairs = [(f, f.with_name(f.name.replace(".result.json", ".record.jsonl"))) for f in sorted(base.glob("*.result.json"))]
            names = [f.name.replace(".result.json", "") for f, _ in pairs]
        else:
            pairs = [(d / "result.json", d / "record.jsonl") for d in sorted(base.iterdir()) if (d / "result.json").exists()]
            names = [r.parent.name for r, _ in pairs]
        for name, (res, rec) in zip(names, pairs):
            yield rnd, name, json.loads(res.read_text()), rec


def per_run(rnd, name, r, rec):
    inst, arm, model, rep = parse_name(rnd, name)
    ref = r["reference"]
    sets = known = repairs = improved = 0
    to_opt = None
    for line in open(rec, encoding="utf8"):
        e = json.loads(line)
        c = e["coord"]
        if c.get("kind") != "exec":
            continue
        p = e["payload"]
        if c["abstraction"] == "repair":
            repairs += 1
            improved += bool(p["improved"])
            sets += len(p["sets"]) if "sets" in p else (1 if p["out"] and not p["reason"].startswith("a list") else 0)
            known += p.get("known", 0)
        if c["abstraction"] == "best" and p["length"] <= ref and to_opt is None:
            to_opt = sets
    return {"round": rnd, "run": name, "instance": inst, "arm": arm, "model": model, "rep": rep,
            "final": r["final"], "reference": ref, "optimum": r["final"] == ref,
            "gap_pct": round(100 * (r["final"] - ref) / ref, 3), "calls": r["calls"], "repairs": repairs,
            "improving_repairs": improved, "sets": sets, "known_sets": known, "sets_to_opt": to_opt,
            "tokens": r["tokens"], "prompt_tokens": r["prompt_tokens"], "cached_tokens": r["cached_tokens"],
            "completion_tokens": r["completion_tokens"], "reasoning_tokens": r["reasoning_tokens"],
            "events": r["events"], "replay": r["replay"]}


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def arms_table(rows):
    g = defaultdict(list)
    for x in rows:
        inst = "series (20 of 30 cities)" if x["round"] == "series-1" else x["instance"]
        g[(x["round"], x["arm"], x["model"], inst)].append(x)
    out = ["| round | arm | model | instance | runs | optimum | mean gap % | median sets to optimum | known sets % | tokens per run | replay |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (rnd, arm, model, inst), v in sorted(g.items()):
        n = len(v)
        sets = sum(x["sets"] for x in v)
        known = sum(x["known_sets"] for x in v)
        out.append(f"| {rnd} | {arm} | {model} | {inst} | {n} | {sum(x['optimum'] for x in v)} | "
                   f"{sum(x['gap_pct'] for x in v) / n:.2f} | {median([x['sets_to_opt'] for x in v if x['sets_to_opt'] is not None])} | "
                   f"{100 * known / max(1, sets + known):.0f} | {sum(x['tokens'] for x in v) // n} | {sum(x['replay'] for x in v)}/{n} |")
    return "\n".join(out)


def out_of_place(stall, ref):
    def nb(w):
        return {w[i]: (w[i - 1], w[(i + 1) % len(w)]) for i in range(len(w))}
    a, b = nb(stall), nb(ref)
    return {c for c in stall if c != 0 and a[c] != b[c]}


def instance(name):
    return json.loads((HERE / "instances" / "series-n30" / f"{name}.json").read_text())


def probe_table(root):
    out = ["| probe | arm | answers | sets | improved % | mean size | precision | base | improved % at 8-10 cities | completion tokens |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for label, base in (("where (laptop)", root / "where"), ("where (cloud)", root / "where-cloud" / "where"),
                        ("consensus (cloud)", root / "cons")):
        if not base.exists():
            continue
        for arm in sorted(d.name for d in base.iterdir() if d.is_dir()):
            recs = [json.loads(Path(f).read_text()) for f in sorted(glob.glob(str(base / arm / "*.json")))]
            rows, bases, comp = [], [], 0
            for rec in recs:
                I = instance(rec["instance"])
                D, A, B, P = I["D"], I["A"], I["B"], I["PAIRS"]
                st, L = rec["request"]["task"]["stall"], rec["request"]["task"]["length"]
                v = lib.repair_verdict({"call": 1, "input": rec["request"], "output": rec["answer"]}, 10, 3, [], D, A, B, P)
                W = out_of_place(st, I["reference"]["walk"])
                bases.append(len(W) / (len(st) - 1))
                comp += rec["provenance"].get("completion_tokens", 0)
                rows += [(len(s), 0 < x < L, len(set(s) & W) / len(s)) for s, x in zip(v["sets"], v["lengths"])]
            n = max(1, len(rows))
            big = [r for r in rows if r[0] >= 8]
            out.append(f"| {label} | {arm} | {len(recs)} | {len(rows)} | {100 * sum(r[1] for r in rows) / n:.0f} | "
                       f"{sum(r[0] for r in rows) / n:.1f} | {sum(r[2] for r in rows) / n:.2f} | {sum(bases) / max(1, len(bases)):.2f} | "
                       f"{100 * sum(r[1] for r in big) / max(1, len(big)):.0f} | {comp} |")
    return "\n".join(out)


def consensus_table(root, draws=8):
    base = root / "cons" / "deepseek-none-modes"
    if not base.exists():
        return ""
    by = defaultdict(list)
    for f in sorted(base.glob("*.json")):
        rec = json.loads(f.read_text())
        by[rec["instance"]].append(rec)
    res = defaultdict(list)
    votes_bins = Counter()
    for name, recs in sorted(by.items()):
        I = instance(name)
        D, A, B, P = I["D"], I["A"], I["B"], I["PAIRS"]
        st, L = recs[0]["request"]["task"]["stall"], recs[0]["request"]["task"]["length"]
        W = out_of_place(st, I["reference"]["walk"])
        votes = Counter()
        for r in recs:
            votes.update({c for s in lib.parse_lists(r["answer"]["content"])[-3:] for c in s if 0 < c < len(D)})
        for c in st[1:]:
            k = votes.get(c, 0)
            b = "0-5" if k <= 5 else "6-9" if k <= 9 else "10-16"
            votes_bins[(b, "n")] += 1
            votes_bins[(b, "w")] += c in W
        rng = random.Random(name)
        for m in (6, 8, 10):
            top = [c for c, _ in sorted(votes.items(), key=lambda x: (-x[1], x[0]))[:m]]
            r = lib.reinsert(st, top, D, A, B, P)
            res[("vote", m)].append(bool(r) and r[1] < L)
            ok = 0
            for _ in range(draws):
                r = lib.reinsert(st, rng.sample(st[1:], m), D, A, B, P)
                ok += bool(r) and r[1] < L
            res[("random", m)].append(ok / draws)
    out = ["| set of m cities | consensus of 16 calls improves | a random set improves (mean of " + str(draws) + " draws) |", "|---|---|---|"]
    for m in (6, 8, 10):
        v, r = res[("vote", m)], res[("random", m)]
        out.append(f"| {m} | {sum(v)}/{len(v)} ({100 * sum(v) / len(v):.0f} %) | {100 * sum(r) / len(r):.0f} % |")
    out += ["", "| calls naming the city | cities | out of place |", "|---|---|---|"]
    for b in ("0-5", "6-9", "10-16"):
        n = votes_bins[(b, "n")]
        out.append(f"| {b} | {n} | {votes_bins[(b, 'w')] / max(1, n):.2f} |")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--out", default=".")
    a = p.parse_args()
    root, out = Path(a.root), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [per_run(*x) for x in runs(root)]
    if rows:                                          # a root with probes only writes probes.md
        with open(out / "runs.csv", "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        (out / "arms.md").write_text(arms_table(rows) + "\n", encoding="utf8")
    (out / "probes.md").write_text("## Probe of where\n\n" + probe_table(root) + "\n\n## Consensus of parallel calls\n\n"
                                   + consensus_table(root) + "\n", encoding="utf8")
    print(f"{len(rows)} runs; runs.csv, arms.md, probes.md in {out}")


if __name__ == "__main__":
    main()
