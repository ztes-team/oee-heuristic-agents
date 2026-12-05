"""The window family F of tsp-anomaly (design, §2), and the instances of its pilot. Not executed
by ZTES.

For each window seed g, generate() of vns-tw draws one reference tour from the depot and, at each
half-width h, windows around the arrival times on that tour; the reference tour therefore stays
feasible at every width of its seed. The 10 precedence pairs of seed g are those generate() draws
at half-width 750, kept at every width of the seed and on its instance without windows, as
tsp-zero kept the pairs of vns-tw. Seeds 101-105 are the main family; seed 100 is the pilot's.

    python examples/tsp-anomaly/family2.py        writes family2.json with every instance's SHA-256
"""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TW = HERE.parent / "vns-tw"
spec = importlib.util.spec_from_file_location("generate_tw", TW / "generate.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

HALF_WIDTHS = [100, 150, 200, 250, 300, 350, 400, 500, 750]
MAIN_SEEDS = [101, 102, 103, 104, 105]
PILOT_SEEDS = [100]
NO_WINDOW = 10 ** 9


def walk_ok(D, A, B, pairs, tour):
    pos = {c: k for k, c in enumerate(tour)}
    if any(pos[p] > pos[q] for p, q in pairs):
        return False
    t = 0
    for a, b in zip(tour, tour[1:] + [0]):
        t = max(t + D[a][b], A[b])
        if t > B[b]:
            return False
    return True


def digest(inst):
    body = json.dumps({k: inst[k] for k in ("seed", "half_width", "A", "B", "PAIRS")},
                      separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(body).hexdigest()


def family(seeds):
    D = json.loads((TW / "system.json").read_text(encoding="utf8"))["constants"]["D"]
    n = len(D)
    out = []
    for g in seeds:
        _, _, pairs, ref = gen.generate(D, W=1500, P=10, seed=g)
        for h in HALF_WIDTHS + [None]:
            if h is None:
                A, B = [0] * n, [NO_WINDOW] * n
            else:
                A, B, _, ref_h = gen.generate(D, W=2 * h, P=10, seed=g)
                assert ref_h == ref, "the reference tour must not depend on the width"
            assert walk_ok(D, A, B, pairs, ref), (g, h)
            inst = {"seed": g, "half_width": h, "A": A, "B": B, "PAIRS": pairs, "reference_tour": ref}
            inst["sha256"] = digest(inst)
            out.append(inst)
    return out


if __name__ == "__main__":
    data = {"note": "Family F of tsp-anomaly and its pilot; see the docstring of family2.py.",
            "main": family(MAIN_SEEDS), "pilot": family(PILOT_SEEDS)}
    (HERE / "family2.json").write_text(json.dumps(data), encoding="utf8")
    print("main:", len(data["main"]), "instances; pilot:", len(data["pilot"]))
