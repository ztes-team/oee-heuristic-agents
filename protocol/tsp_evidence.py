"""Opt-in evidence for new tsp-anomaly runs. The frozen engine and its result stay unchanged."""
import hashlib
import json

from .tsp_checker import Checker
from .tsp_engine import Run


def _canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class AuditedRun(Run):
    """Track the actual G6 certificates of the examples retained by Run.decide."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.opt_walk or "G6" not in self.arm.units:
            raise ValueError("a designated tour and a G6 arm are required")
        self._selected = {}
        self._cuts = []
        self._candidate = None

    def judge(self, prefix, length, t, c, mode="first"):
        certs, long = super().judge(prefix, length, t, c, mode)
        # Diagnostic interventions use mode="all" and cannot supply the actual evidence.
        if mode == "first" and c == self._candidate and certs and certs[0]["unit"] == "G6":
            self._by = certs[0]["evidence"]["by"]
        return certs, long

    def decide(self, prefix, length, t, on_opt):
        target = self.opt_walk[len(prefix)]
        self._candidate = target if on_opt else None
        self._by = None
        before = len(self.counterexamples)
        choice = super().decide(prefix, length, t, on_opt)
        if len(self.counterexamples) > before and self.counterexamples[before]["unit"] == "G6":
            # A memo entry is created after choosing its final city. Read its position
            # before tracking this decision, so a cut can only cite an earlier choice.
            by = tuple(self._by)
            self._cuts.append({"example": before + 1, "decision": self.decisions,
                               "by": list(by), "by_decision": self._selected[by]})
        # G6 requires both the same last city and the same visited set. Only these
        # prefixes can ever justify a cut of the designated tour at this depth.
        if choice == target and set(prefix) == set(self.opt_walk[:len(prefix)]):
            self._selected[tuple(prefix) + (choice,)] = self.decisions
        return choice

    def run(self):
        result = super().run()
        return {"model_sha256": hashlib.sha256(_canonical(self.m.data())).hexdigest(),
                "designated_tour": list(self.opt_walk), "result": result, "g6": self._cuts}

    def verify(self, saved):
        """Use a fresh run configured by the caller. Check dominance and replay the sample's origin."""
        checker = Checker(self.m.data())
        examples = saved["result"]["counterexamples"]
        expected = [i for i, e in enumerate(examples, 1) if e["unit"] == "G6"]
        if [cut["example"] for cut in saved["g6"]] != expected:
            raise ValueError("G6 sample coverage differs")
        for cut in saved["g6"]:
            at, source = cut["decision"], cut["by_decision"]
            if type(at) is not int or type(source) is not int or not 0 < source < at:
                raise ValueError("G6 witness must precede the cut")
            example = examples[cut["example"] - 1]
            ok, why = checker.check(dict(example, evidence={"by": cut["by"]}))
            if not ok or example["valid"] is not True:
                raise ValueError(f"invalid G6 witness: {why}")
        if _canonical(saved) != _canonical(self.run()):
            raise ValueError("saved G6 audit differs from the deterministic run")
