"""The window family of tsp-zero (DESIGN.md §1): ftv38 with the windows of vns-tw generated again at
smaller widths, and once without windows; the 10 precedence pairs of vns-tw are kept throughout.
Not executed by ZTES.

The windows come from generate() of vns-tw with the same seed, so the reference tour is the same
and stays feasible at every width. The reference values are added by optima.py.

    python examples/tsp-zero/family.py          writes family.json (windows only)
"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TW = HERE.parent / "vns-tw"
spec = importlib.util.spec_from_file_location("generate_tw", TW / "generate.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

HALF_WIDTHS = [100, 250, 500, 750, None]     # None: no windows
NO_WINDOW = 10 ** 9


def family():
    sysj = json.loads((TW / "system.json").read_text(encoding="utf8"))["constants"]
    D, PAIRS = sysj["D"], sysj["PAIRS"]
    out = []
    for h in HALF_WIDTHS:
        if h is None:
            n = len(D)
            A, B = [0] * n, [NO_WINDOW] * n
        else:
            A, B, pairs, ref = gen.generate(D, W=2 * h, P=10, seed=1)
            if h == 750:
                assert A == sysj["A"] and B == sysj["B"] and pairs == PAIRS, "must reproduce vns-tw"
        out.append({"half_width": h, "A": A, "B": B})
    return {"note": "ftv38 with the windows of vns-tw (generate.py, seed 1) at maximal half-widths 100, 250, "
                    "500, 750 (the instance of vns-tw) and without windows; the 10 precedence pairs of vns-tw "
                    "are kept at every width. Reference values: see optima.py.",
            "PAIRS": PAIRS, "instances": out}


if __name__ == "__main__":
    f = family()
    (HERE / "family.json").write_text(json.dumps(f), encoding="utf8")
    print("wrote family.json:", [x["half_width"] for x in f["instances"]])
