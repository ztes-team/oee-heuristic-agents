"""Observe the published engines at decision boundaries without changing their policies."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from protocol import rng, tsp_units as units, tsp_coop_engine as coop, tsp_engine as anomaly


def read_json(path):
    return json.loads((ROOT / path).read_bytes())


def canonical(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inputs(arm, seed, budget, width=750):
    require(type(budget) is int and 0 < budget <= 100000, "budget outside the small replay scope")
    require(type(seed) is int and 0 <= seed < 10**8, "seed outside the C2 key range")
    matrix = read_json("examples/vns-tw/system.json")["constants"]["D"]
    config = dict(arm=arm, seed=seed, budget=budget, width=width)
    if arm in ("RR", "PR", "P3"):
        require(width == 750, "cooperative study uses width 750")
        family = read_json("examples/tsp-zero/family.json")
        instance, = [i for i in family["instances"] if i["half_width"] == width]
        fixture = read_json("examples/tsp-coop/fixtures/p3_state.json")
        state = fixture["state"]
        start, = [t["walk"] for t in state["earlier_feasible_tours"] if t["id"] == "U3786"]
        config.update(study="coop", start=start)
        if arm == "P3":
            require(budget == 1, "P3 is a single controlled opening")
            config.update(control=state["prefix"], draw=int(fixture["draw"]["primary"]["r_uint64_decimal"]))
        pairs = family["PAIRS"]
    else:
        require(budget <= 20000, "small-budget check ends below G15 activation")
        require(arm in anomaly.ARMS and width in (250, 750), "unknown anomaly case")
        family = read_json("examples/tsp-anomaly/family2.json")
        instance, = [i for i in family["main"] if i["seed"] == 101 and i["half_width"] == width]
        pairs = instance["PAIRS"]
        config.update(study="anomaly", window_seed=101, instance=instance["sha256"])
    config["model"] = dict(D=matrix, A=instance["A"], B=instance["B"], pairs=pairs)
    return config


def reason(cert):
    """Keep the first premise for each cut. G7 stores the sum of the bound terms."""
    e, u = cert["evidence"], cert["unit"]
    if u == "G6":
        return [cert["ext"], u, e["by"]]
    if u == "G5d":
        return [cert["ext"], u, [e["city"], e["bound"]]]
    if u == "G4":
        return [cert["ext"], u, e["pair"]]
    if u == "G7":
        return [cert["ext"], u, sum(v for j, v in e["terms"])]
    return [cert["ext"], u, []]


def frontier(memo, key):
    return [[d, t, list(p)] for d, t, p in memo.get(key, [])]


class ObserveCoop(coop.CoopRun):
    def __init__(self, config, emit):
        m = units.Model(**config["model"])
        super().__init__(m, config["arm"], config["seed"], config["budget"], config["start"])
        require(self.U0 == 3786, "bad initial tour")
        self.emit, self.serial = emit, {}

    def check(self, cert):
        super().check(cert)
        require(self.invalid == 0, self.first_invalid)
        self.row["cuts"].append(reason(cert))

    def decide(self, k):
        p, d, t = self.state[k]
        self.row.update(prefix=p[:], length=d, time=t, previous=self.last_close[k],
                        mask=coop.mask_of(p), attempt=self.restart_draws[k])
        self.old = {x: frontier(self.memo, (self.row["mask"] | (1 << x), x))
                    for x in range(self.m.N) if x not in p}
        answer = super().decide(k)
        self.row.update(choice=answer, decision=self.decisions[k], draw=rng.draw(self.seed, "construct", k, self.decisions[k]))
        return answer

    def judge_g7(self, prefix, length, t, cands):
        out = super().judge_g7(prefix, length, t, cands)
        if "before" not in self.row:
            self.row.update(before=cands[:], first=out[:])
        self.row["open"] = out[:]
        return out

    def compute(self, prefix, cands, j, k):
        missing = self.missing(prefix, cands, j)
        super().compute(prefix, cands, j, k)
        self.row["reports"].append([j, [[c, self.cache[self.key(prefix, c, j)][0]]
                                      for c in missing if self.key(prefix, c, j) in self.cache]])

    def fresh_reports(self, prefix, cands, k):
        fresh = super().fresh_reports(prefix, cands, k)
        self.row["fresh"] = [list(x) for x in sorted(fresh)]
        return fresh

    def world(self, prefix, length, cands, masked_reports, r):
        city, eligible = super().world(prefix, length, cands, masked_reports, r)
        self.row["worlds"].append([[list(x) for x in masked_reports], eligible, city])
        return city, eligible

    def step(self, k):
        ops, joint = self.ops.copy(), self.joint
        self.row = row = dict(n=self.openings+1, k=k, reports=[], cuts=[], worlds=[], memory=[])
        super().step(k)
        c, mask = row["choice"], row["mask"]
        if c is not None:
            current = frontier(self.memo, (mask | 1 << c, c))
            if current != self.old[c]:
                row["memory"] = [c, current]
        change = row["memory"] or any(entries for _, entries in row["reports"])
        if change:
            self.serial[mask] = self.serial.get(mask, 0) + 1
        row.update(serial=self.serial[mask] if change else 0, ptr=self.ptr.copy(), joint=self.joint > joint,
                   next=self.state[k], incumbent=list(self.incumbent),
                   ops={name: total - ops[name] for name, total in self.ops.items()})
        self.emit(row)


def generate(config, path):
    digest = hashlib.sha256()
    with gzip.open(path, "xb", compresslevel=2) as f:
        def emit(row):
            line = canonical(row) + b"\n"
            digest.update(line)
            f.write(line)
        if config["arm"] == "P3":
            fixture = read_json("examples/tsp-coop/fixtures/p3_state.json")
            st, exp = fixture["state"], fixture["expected"]
            emit({"prefix":st["prefix"], "length":st["length"], "time":st["time"], "U":3786,
                  "draw":config["draw"], "before":exp["bound_column_order"],
                  "worlds":[[a["bounds"],a["eligible"],a["accepted"]] for a in exp["arms"]]})
            result = {"openings": 1, "source": "controlled P3 fixture"}
        else:
            observer = ObserveCoop if config["study"] == "coop" else ObserveAnomaly
            result = observer(config, emit).run()
    return {"native_sha256": digest.hexdigest(), "summary": result}


class ObserveAnomaly(anomaly.Run):
    """Keep the native loop intact. Close the preceding row after its effects are visible."""
    def __init__(self, job, emit):
        super().__init__(units.Model(**job["model"]), anomaly.ARMS[job["arm"]], job["seed"], job["budget"])
        self.emit, self.serial, self.row = emit, {}, None

    def judge(self, prefix, length, t, c, mode="first"):
        certs, long = super().judge(prefix, length, t, c, mode)
        if mode == "first":
            if certs:
                self.row["cuts"].append(reason(certs[0]))
            elif long:
                self.row["cuts"].append([c,"A5",[]])
            else:
                self.row["open"].append(c)
        return certs, long

    def count(self, taken, failed):
        self.row["end"] = "failed" if failed else "tour"
        super().count(taken, failed)

    def finish(self):
        row = self.row
        if row is None:
            return
        c, mask = row["choice"], row["mask"]
        if c is not None and "G6" in self.arm.units:
            current = frontier(self.memo, (mask | 1 << c, c))
            if current != self.old:
                row["memory"] = [c, current]
                self.serial[mask] = self.serial.get(mask, 0) + 1
                row["serial"] = self.serial[mask]
        row["incumbent"] = list(self.incumbent) if self.incumbent else None
        row["good"] = [[length, path] for length,path,arcs in self.good]
        self.emit(row)

    def decide(self, prefix, length, t, on_opt):
        self.finish()
        self.row = row = dict(n=self.decisions + 1, attempt=self.attempts, prefix=prefix[:], length=length,
                              time=t, mask=coop.mask_of(prefix), cuts=[], open=[], weights=[], draws=[],
                              end="", memory=[], serial=0)
        prior = self.ops
        c = super().decide(prefix, length, t, on_opt)
        row.update(choice=c, ops=self.ops - prior, total=self.ops, draw=None)
        self.old = frontier(self.memo, (row["mask"] | 1 << c, c)) if c is not None else []
        rest = [i for i in range(self.m.N) if i not in prefix]
        if self.arm.draws_only:
            for i in range(row["ops"]):
                r = rng.draw(self.seed, "construct", 0, self.decisions, i)
                row["draws"].append([r, rest[rng.uniform_index(r, len(rest))]])
            if c is not None:
                row["open"] = [c]
        elif row["ops"] == len(rest):
            row["draw"] = rng.draw(self.seed, "construct", 0, self.decisions)
            row["weights"] = self.weights(prefix[-1], row["open"]) if self.arm.empirical else [1]*len(row["open"])
        return c

    def run(self):
        result = super().run()
        self.finish()
        require(result["invalid"] == 0 and result["ops"] == self.budget, "native certificates or budget")
        return result


if __name__ == "__main__":
    arm, seed, budget, dest = sys.argv[1:]
    print(json.dumps(generate(inputs(arm, int(seed), int(budget)), dest)))
