"""Spend a single 600-read allowance across ten starts without using outcomes to allocate."""
import csv
import json
from fractions import Fraction
from pathlib import Path
from statistics import mean

from cost import curve
from score import Evaluator


ROOT = Path(__file__).resolve().parent
CAP = 600


def rotations(total, curves):
    # The rotating first recipient gives each start an equal chance at every extra check.
    n = len(curves)
    base, extra = divmod(total, n)
    returns = []
    for first in range(n):
        budgets = [base + int((i-first) % n < extra) for i in range(n)]
        assert sum(budgets) == total and max(budgets) <= 12
        score = mean(c[b] for c, b in zip(curves, budgets))
        returns.append({"first": first, "budgets": budgets, "mean_length": score})
    return mean(x["mean_length"] for x in returns), returns


def main():
    costs = json.loads((ROOT / "cost.json").read_bytes())
    states = json.loads((ROOT.parent / "llm-context-pilot-v4" / "all_starts.json").read_bytes())["starts"]
    by_key = {(x["matrix"], x["start"]): x for x in states}
    ev = Evaluator()
    results = {}
    for name, instance in [("base", ev.dev), ("db8", ev.probe)]:
        results[name] = {}
        for policy in ("narrow", "wide", "certificate"):
            rows = sorted((x for x in costs["per_start"] if x["matrix"] == name and
                           x["policy"] == policy and x["regime"] == "sixty_arc_reads"),
                          key=lambda x: x["start"])
            overhead = sum(Fraction(x["setup_share"]) + x["bound_reads"] for x in rows)
            assert overhead.denominator == 1
            total = (CAP - int(overhead)) // 5
            curves = []
            for x in rows:
                s = by_key[name, x["start"]]
                _, c = curve(instance, x["start"], s["packet"], s[x["action"]]["retained"])
                curves.append(c)
            average, detail = rotations(total, curves)
            result = {"policy":policy,"decision_reads":int(overhead),"repair_attempts":total,
                      "total_reads":5*total+int(overhead),"expected_length":average,
                      "start_order":[x["start"] for x in rows],"rotations":detail}
            if policy == "certificate":
                # Derived price threshold on the identical allocation curve. Allocation
                # within a trial never uses this hindsight break-even calculation.
                thresholds = {}
                for fixed in ("narrow", "wide"):
                    baseline = results[name][fixed]["expected_length"]
                    needed = next(n for n in range(121) if rotations(n, curves)[0] < baseline)
                    thresholds[fixed] = {"minimum_attempts_for_strict_gain": needed,
                                         "maximum_integer_overhead_reads": CAP - 5*needed}
                result["derived_break_even"] = thresholds
            results[name][policy] = result
    (ROOT / "pooled.json").write_bytes((json.dumps(results, indent=2, default=str) + "\n").encode())
    with (ROOT / "pooled.csv").open("w", newline="", encoding="utf8") as out:
        w = csv.writer(out)
        w.writerow(["matrix", "policy", "decision_reads", "repair_attempts", "total_reads", "expected_length"])
        for name, policies in results.items():
            for policy, r in policies.items():
                w.writerow([name, policy, r["decision_reads"], r["repair_attempts"],
                            r["total_reads"], r["expected_length"]])


if __name__ == "__main__":
    main()
