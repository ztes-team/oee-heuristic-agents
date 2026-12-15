"""Summarize and validate a complete fresh-report recount from recount.py.

The six pilot runs establish the gate independently of the 76 main runs. Only
the pilot has publicly available original per-run outcomes in this checkout.
The main trajectory comparison uses the published aggregate and paired outcomes.
"""
import argparse
import json
import runpy
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STATS = runpy.run_path(str(ROOT / "examples/tsp-anomaly/analysis.py"))
PILOT_SEEDS = (904, 905, 906)
MAIN_SEEDS = tuple(range(1, 39))
ARMS = ("RR", "PR")
BUDGET = 50_000
TRAJECTORY_FIELDS = (
    "openings", "ops", "decisions_with_two_fresh", "forced_ends", "attempts", "restarted",
    "tours", "start", "best", "best_walk", "first_improvement", "curve", "exclusions",
    "checks", "invalid", "first_invalid", "replays", "reproduced",
)


def verify(actual, expected, name):
    if actual != expected:
        raise ValueError(f"{name}: expected {expected!r}, found {actual!r}")


def records(path):
    with path.open(encoding="utf-8-sig") as file:
        return [json.loads(line) for line in file if line.strip()]


def index_rows(rows, seeds):
    expected = {(arm, seed) for arm in ARMS for seed in seeds}
    indexed = {}
    for row in rows:
        key = row["order"], row["seed"]
        if key in indexed:
            raise ValueError(f"duplicate run {key}")
        indexed[key] = row
    verify(sorted(indexed), sorted(expected), "run identities")
    return indexed


def validate_row(row):
    label = f"{row['order']}/{row['seed']}"
    verify(row["openings"], BUDGET, label + " budget")
    verify(row["start"], 3786, label + " incumbent at start")
    verify(sum(row["exclusions"].values()), row["checks"], label + " exclusion checks")
    verify((row["invalid"], row["first_invalid"]), (0, None), label + " invalid certificates")
    fresh = row["decisions_with_two_fresh"]
    if not 0 <= fresh <= BUDGET:
        raise ValueError(label + " out-of-range fresh-decision count")
    verify((row["replays"], row["reproduced"]), (fresh, fresh), label + " reproduced choices")
    curve = row["curve"]
    verify(curve[0], [0, row["start"]], label + " start of curve")
    for (opening, best), (next_opening, next_best) in zip(curve, curve[1:]):
        if not (opening < next_opening <= BUDGET and next_best < best):
            raise ValueError(label + " invalid incumbent improvement")
    verify(row["first_improvement"], curve[1][0] if len(curve) > 1 else None, label + " first improvement")
    verify(row["best"], curve[-1][1], label + " final tour")
    events = row["positive_openings"]
    ids = set()
    for event in events:
        opening = event["opening"]
        if type(opening) is not int or opening in ids or not 1 <= opening <= BUDGET:
            raise ValueError(f"{label} duplicate or invalid opening {opening}")
        ids.add(opening)
        verify((event["constructor"], event["decision"]),
               ((opening - 1) % 3, (opening - 1) // 3 + 1), f"{label} opening {opening}")
        if not all(type(event[k]) is bool for k in ("legacy", "corrected")) or not (
                event["legacy"] or event["corrected"]):
            raise ValueError(f"{label} invalid classification at {opening}")
    for mask, count in (("legacy", "legacy_joint"), ("corrected", "joint_changes")):
        verify(sum(e[mask] for e in events), row[count], f"{label} {mask} positive openings")
    verify(row["joint_per_1000"], 1000 * row["joint_changes"] / BUDGET, label + " corrected rate")
    if len(ids) > fresh:
        raise ValueError(label + " positive openings exceed eligible openings")
    corrected_ids = sorted(e["opening"] for e in events if e["corrected"])
    verify([e["opening"] for e in row["examples"]], corrected_ids[:5], label + " corrected examples")


def verify_pilot(pilot, historic_rows):
    original = index_rows([r["result"] for r in historic_rows], PILOT_SEEDS)
    for record in historic_rows:
        job = record["job"]
        verify((job["kind"], job["arm"], job["seed"], job["budget"]),
               ("coop2", record["result"]["order"], record["result"]["seed"], BUDGET), "pilot metadata")
    for key, row in pilot.items():
        historic = original[key]
        for field in TRAJECTORY_FIELDS:
            verify(row[field], historic[field], f"historical pilot {key} {field}")
        verify(row["legacy_joint"], historic["joint_changes"], f"historical pilot {key} joint changes")
        openings = sorted(e["opening"] for e in row["positive_openings"] if e["legacy"])
        verify(openings[:5], [e["opening"] for e in historic["examples"]], f"historical pilot {key} examples")


def rates(count, openings):
    return {"count": count, "per_1000": 1000 * count / openings,
            "poisson_upper95_per_1000": 1000 * STATS["poisson_upper"](count) / openings}


def aggregate(rows):
    openings = sum(r["openings"] for r in rows)
    fresh = sum(r["decisions_with_two_fresh"] for r in rows)
    events = [e for r in rows for e in r["positive_openings"]]
    retained = sum(e["legacy"] and e["corrected"] for e in events)
    lost = sum(e["legacy"] and not e["corrected"] for e in events)
    gained = len(events) - retained - lost
    return {
        "runs": len(rows), "openings": openings, "decisions_with_two_fresh": fresh,
        "exclusion_checks": sum(r["checks"] for r in rows), "invalid": sum(r["invalid"] for r in rows),
        "legacy": rates(retained + lost, openings), "corrected": rates(retained + gained, openings),
        "retained": retained, "lost": lost, "gained": gained, "union": len(events),
        "corrected_share_among_two_fresh": (retained + gained) / fresh if fresh else None,
    }


def compare(rows, seeds, value, higher):
    pairs = [(value(rows[("PR", s)]), value(rows[("RR", s)])) for s in seeds]
    return STATS["compare"](pairs, lambda a, b: ((a > b) - (a < b)) * (1 if higher else -1))


def group_summary(rows, seeds):
    all_rows = list(rows.values())
    summary = aggregate(all_rows)
    summary["by_arm"] = {arm: aggregate([rows[arm, s] for s in seeds]) for arm in ARMS}
    for mask, field in (("legacy", "legacy_joint"), ("corrected", "joint_changes")):
        comparison = compare(rows, seeds, lambda row: row[field], higher=True)
        summary[mask]["descriptive_pairs_PR_vs_RR"] = {k: comparison[k] for k in ("wins", "losses", "ties")}
    for label, legacy in (("lost", True), ("gained", False)):
        summary[label + "_events"] = [
            {"arm": arm, "seed": seed, "opening": e["opening"],
             "constructor": e["constructor"], "decision": e["decision"]}
            for arm, seed in sorted(rows) for e in rows[arm, seed]["positive_openings"]
            if e["legacy"] == legacy and e["legacy"] != e["corrected"]
        ]
    return summary


def summarize(recount_rows, historic_pilot, published):
    all_rows = index_rows(recount_rows, MAIN_SEEDS + PILOT_SEEDS)
    for row in all_rows.values():
        validate_row(row)
    pilot = {key: row for key, row in all_rows.items() if key[1] in PILOT_SEEDS}
    main = {key: row for key, row in all_rows.items() if key[1] in MAIN_SEEDS}
    verify_pilot(pilot, historic_pilot)
    P = group_summary(pilot, PILOT_SEEDS)
    M = group_summary(main, MAIN_SEEDS)
    P["gate_threshold"] = 5
    for mask, field in (("legacy", "legacy_joint"), ("corrected", "joint_changes")):
        counts = [pilot[arm, seed][field] for arm in ARMS for seed in PILOT_SEEDS]
        P[mask]["counts_by_arm_seed"] = {arm: [pilot[arm, s][field] for s in PILOT_SEEDS] for arm in ARMS}
        P[mask]["median_per_run"] = median(counts)
        P[mask]["gate_met"] = median(counts) >= P["gate_threshold"]
    hc1, hc2 = published["HC1"], published["HC2"]
    for field in ("openings", "decisions_with_two_fresh"):
        verify(M[field], hc1[field], "published main " + field)
    for key, field in (("count", "joint_changes"), ("per_1000", "per_1000"),
                       ("poisson_upper95_per_1000", "upper95_per_1000")):
        verify(M["legacy"][key], hc1[field], "published main " + field)
    for key, field in (("runs", "runs"), ("exclusion_checks", "certificates_checked"), ("invalid", "invalid")):
        verify(M[key], hc2[field], "published main " + field)
    verify(compare(main, MAIN_SEEDS, lambda row: row["legacy_joint"], higher=True),
           hc1["described_pairs"], "published main historical pairs")
    # A miss is assigned its opening budget by the frozen analysis. Final lengths come from curves.
    secondary = {
        "first_improvement": compare(main, MAIN_SEEDS, lambda r: r["first_improvement"]
                                     if r["first_improvement"] is not None else r["openings"], higher=False),
        "final_tour": compare(main, MAIN_SEEDS, lambda r: r["best"], higher=False),
    }
    adjusted = STATS["holm"]([c["p_sign"] for c in secondary.values()])
    for (name, c), p in zip(secondary.items(), adjusted):
        c["p_holm"] = p
        c["verdict"] = STATS["verdict"](p, c["wins"], c["losses"])
        verify(c, published[name], "published main " + name)
    M["secondary_PR_vs_RR"] = secondary
    return {
        "source": "native", "ztes_check": "open", "budget_openings_per_run": BUDGET,
        "pilot_seed_order": list(PILOT_SEEDS), "main_seed_range": [MAIN_SEEDS[0], MAIN_SEEDS[-1]],
        "interval_method": "Upper endpoint of the frozen two-sided 95% Poisson interval for the pooled count.",
        "historical_validation": {
            "pilot": "Compared individual counts, opening identities in the published examples, and trajectory fields.",
            "main": "Compared aggregate counts, paired outcomes and secondary tests to the published analysis.",
        },
        "pilot": P, "main": M,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=HERE / "fresh_mask_runs.jsonl")
    parser.add_argument("--pilot", type=Path, default=ROOT / "results/coop_pilot2.jsonl")
    parser.add_argument("--published", type=Path, default=ROOT / "examples/tsp-anomaly/results/analysis.json")
    parser.add_argument("--out", type=Path, help="write a new JSON file; default is standard output")
    args = parser.parse_args()
    result = summarize(records(args.runs), records(args.pilot),
                       json.loads(args.published.read_text(encoding="utf-8-sig"))["coop"])
    output = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.out is None:
        print(output, end="")
    else:
        with args.out.open("x", encoding="utf-8") as file:
            file.write(output)


if __name__ == "__main__":
    main()
