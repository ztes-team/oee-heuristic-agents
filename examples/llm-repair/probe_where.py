"""A probe of "where": do the sets a diagnosis names hold the cities that are out of place?

    ZTES=../ztes-minimal python examples/llm-repair/probe_where.py --keys llm.env --out runs/where \
        --instances "examples/llm-repair/instances/series-n30/*.json" \
        --arm deepseek-think [--samples 2] [--parallel 4]

Every instance gives one stuck tour: the greedy tour of construct after local search, the first stall
of every arm of llm-organize, the same for every model. Each arm is asked once per sample for K = 3
sets at that tour, with the request of llm-organize (rules and instance first, the task last). Every
set is taken out and put back (reinsert, as the repair does) and compared, after the call, with the
proved optimum of the instance, which no request contains:

    improved   the repair gives a shorter feasible tour than the stuck one
    precision  the share of the cities of the set whose predecessor or successor differs from the optimum
    base       the share of such cities in the whole stuck tour (what a random set gets on average)

Arms: random (the control of random_sets.py, no model), deepseek-none (no reasoning), deepseek-think
(reasoning, 32000 tokens in all), astra (gpt-6.2-astra, medium reasoning). Each answer is kept in
--out as JSON (request, answer, provenance, error); a second call of the same command reads it and does
not ask again. The key is never written.
"""
import argparse
import glob
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZTES = Path(os.environ.get("ZTES", HERE.parents[2] / "ztes-minimal")).resolve()   # a checkout of ZTES Minimal
SYSTEM = ZTES / "examples" / "llm-organize"                                          # the example the study runs
sys.path.insert(0, str(ZTES))
sys.path.insert(0, str(SYSTEM))
import lib  # noqa: E402
import random_sets  # noqa: E402

ARMS = {  # base url, model, key name, reasoning effort
    "random":         (None, "random-sets", None, "none"),
    "deepseek-none":  ("https://api.deepseek.com", "deepseek-v4-pro", "DEEPSEEK_API_KEY", "none"),
    "deepseek-think": ("https://api.deepseek.com", "deepseek-v4-pro", "DEEPSEEK_API_KEY", "low"),
    "astra":          ("https://api.openai.com/v1", "gpt-6.2-astra", "OPENAI_API_KEY", "medium"),
}
K, R = 3, 10
MODES = [  # as arm D6vm of live.py
    "the legs of the tour that are long compared with the distances from their cities to other cities.",
    "the cities that wait long for their windows to open.",
    "the cities whose start is close to their latest start, so that they leave no slack.",
    "the cities tied by the precedence pairs.",
    "one stretch of consecutive cities in the first half of the tour.",
    "one stretch of consecutive cities in the second half of the tour."]
SYSTEM_END = ("End every answer with one JSON list of city numbers, and write nothing after it.",
              "End every answer with the JSON lists the task asks for, and write nothing after them.")
TASK_END = ("Give the cities as a JSON list.",
            "Give {K} such sets, each from a different idea of what is wrong, as a distribution: one line per set,"
            " the probability that taking it out leads to a shorter tour, then the set as a JSON list."
            " Draw the sets from the whole distribution, not only the most likely ones."
            " Think briefly; the answer is only the lines.")


def keys(path):
    out = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def out_of_place(stall, ref):
    """The cities of the stuck tour (not city 0) whose predecessor or successor differs from that in the
    optimum (the tours are directed: the windows give them a direction)."""
    def nb(w):
        return {w[i]: (w[i - 1], w[(i + 1) % len(w)]) for i in range(len(w))}
    a, b = nb(stall), nb(ref)
    return {c for c in stall if c != 0 and a[c] != b[c]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--instances", required=True)
    p.add_argument("--arm", required=True, choices=sorted(ARMS))
    p.add_argument("--samples", type=int, default=2)
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument("--modes", action="store_true", help="sample s looks first at principle s of MODES (rotating), as D6vm does")
    a = p.parse_args()

    system = json.loads((SYSTEM / "system.json").read_text(encoding="utf8"))["constants"]
    sysmsg = system["SYSTEM"].replace(*SYSTEM_END)
    task = system["DIAGNOSE_TASK"].replace(*TASK_END)
    base, model, keyname, effort = ARMS[a.arm]
    if a.arm == "random":
        adapter = None
    else:
        k = keys(a.keys).get(keyname)
        if not k:
            sys.exit(f"{keyname} is not in {a.keys}")
        os.environ.update(LLM_BASE_URL=base, LLM_MODEL=model, LLM_API_KEY=k, LLM_TIMEOUT=os.environ.get("LLM_TIMEOUT", "900"))
        from ztes.external import llm
        adapter = llm.Adapter()
    out = Path(a.out) / (a.arm + ("-modes" if a.modes else ""))
    out.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def one(path, sample):
        inst = json.loads(Path(path).read_text(encoding="utf8"))
        D, A, B, P = inst["D"], inst["A"], inst["B"], inst["PAIRS"]
        name = Path(path).stem
        stall = lib.descend(lib.construct(D, A, B, P), D, A, B, P)
        length = lib.evaluate(stall, D, A, B, P)[1]
        modes = [MODES[(sample - 1) % len(MODES)]] if a.modes else []
        req = lib.diagnose_request(lib.static_prefix(sysmsg, D, A, B, P), {"walk": stall, "length": length}, [],
                                   task, R, K, modes, effort, D, A, B, "probe-where:" + name)
        req["max_tokens"] = 32000
        f = out / f"{name}-{sample}.json"
        if f.exists():
            rec = json.loads(f.read_text(encoding="utf8"))
        else:
            if adapter is None:
                ans, prov, err = {"content": random_sets.answer(req["messages"][-1]["content"], f"{name}-{sample}", K)}, {"model": random_sets.MODEL}, ""
            else:
                ans, _, prov, err = adapter.invoke(req)
            rec = {"instance": name, "sample": sample, "arm": a.arm, "request": req, "answer": ans, "provenance": prov, "error": err}
            f.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf8")
        v = lib.repair_verdict({"call": 1, "input": rec["request"], "output": rec["answer"]}, R, K, [], D, A, B, P)
        wrong = out_of_place(stall, inst["reference"]["walk"])
        rows = [{"size": len(s), "improved": 0 < L < length, "precision": len(set(s) & wrong) / len(s)}
                for s, L in zip(v["sets"], v["lengths"])]
        with lock:
            print(f"{name}-{sample}: sets {[r['size'] for r in rows]} improved {[r['improved'] for r in rows]}"
                  f" error {rec['error'][:60]!r} tokens {rec['provenance'].get('completion_tokens', 0)}", flush=True)
        return {"rows": rows, "base": len(wrong) / (len(stall) - 1), "prov": rec["provenance"], "error": rec["error"]}

    jobs = [(f, s) for f in sorted(glob.glob(a.instances)) for s in range(1, a.samples + 1)]
    with ThreadPoolExecutor(a.parallel) as ex:
        res = list(ex.map(lambda j: one(*j), jobs))
    rows = [r for x in res for r in x["rows"]]
    n = max(1, len(rows))
    print(f"\n{a.arm}: answers {len(res)}, errors {sum(1 for x in res if x['error'])}, sets {len(rows)},"
          f" improved {sum(r['improved'] for r in rows)} ({100 * sum(r['improved'] for r in rows) / n:.0f} %),"
          f" mean size {sum(r['size'] for r in rows) / n:.1f}, precision {sum(r['precision'] for r in rows) / n:.2f}"
          f" (base {sum(x['base'] for x in res) / max(1, len(res)):.2f})")
    print("tokens:", {k: sum(x["prov"].get(k, 0) for x in res) for k in ("prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens")})
    for lo, hi in ((1, 4), (5, 7), (8, 10)):
        g = [r for r in rows if lo <= r["size"] <= hi]
        if g:
            print(f"  size {lo}-{hi}: {sum(r['improved'] for r in g)}/{len(g)} improved, precision {sum(r['precision'] for r in g) / len(g):.2f}")
    (Path(a.out) / f"{a.arm}-summary.json").write_text(json.dumps({"arm": a.arm, "answers": res}, indent=1))


if __name__ == "__main__":
    main()
