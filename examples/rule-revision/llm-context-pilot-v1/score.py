"""Deterministic four-city evaluator. The fixture and probe stay on the evaluator side."""

import argparse
import hashlib
import itertools
import json
import math
from collections import Counter
from pathlib import Path


FIXTURE = Path(__file__).resolve().parent.parent / "llm-ontology-context-example.json"
FIXTURE_SHA256 = "98526e3a2f1719a21ceb7624042076a15ac113df92933e1a325e9d19e4cfdde4"
TERMS = ("u", "pred(u)", "succ(u)")
FEATURES = ("arrival", "deadline", "slack")


def unique_keys(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate key {key}")
        value[key] = item
    return value


def reject_constant(value):
    raise ValueError(f"illegal JSON constant {value}")


def parse_response(raw):
    value = json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
    if not isinstance(value, dict) or set(value) != {"target", "base_version", "body"}:
        raise ValueError("expected exactly target, base_version and body")
    if value["target"] != "repair.select" or value["base_version"] != "v1":
        raise ValueError("wrong target or base_version")
    body = value["body"]
    if not isinstance(body, dict) or set(body) != {"bind", "emit"}:
        raise ValueError("expected exactly bind and emit")
    bind, emit = body["bind"], body["emit"]
    if not (isinstance(bind, list) and len(bind) == 5 and bind[0] == "u"
            and bind[1] in ("argmin", "argmax") and bind[2] == "eligible"
            and bind[3] in FEATURES and bind[4] == "id"):
        raise ValueError("invalid bind")
    if not (isinstance(emit, list) and 1 <= len(emit) <= 11 and emit[0] == "eligible-set"
            and all(term in TERMS for term in emit[1:])):
        raise ValueError("invalid emit")
    return body


class Instance:
    def __init__(self, data, overrides=None):
        self.data = data
        self.depot = data["depot"]
        self.cities = frozenset(data["cities"])
        self.cost = dict.fromkeys(data["arc_cost_one"], 1)
        self.cost.update(dict.fromkeys(data["arc_cost_two"], 2))
        self.cost.update(overrides or {})
        self.tours = {}
        for permutation in itertools.permutations(data["cities"]):
            tour = "".join(permutation)
            if any(tour.index(a) >= tour.index(b) for a, b in data["precedence"]):
                continue
            route = self.depot + tour + self.depot
            clock = data["start_time"]
            length = 0
            features = {}
            for start, end in zip(route, route[1:]):
                duration = self.cost.get(start + end, data["other_distinct_arc_cost"])
                length += duration
                clock += duration
                if end == self.depot:
                    continue
                earliest, deadline = data["windows"][end]
                if clock > deadline:
                    break
                arrival = clock
                clock = max(clock, earliest)
                features[end] = {"arrival": arrival, "deadline": deadline, "slack": deadline - arrival}
                clock += data["service_time"]
            else:
                self.tours[tour] = length, features

    def trial(self, body, tour):
        original, features = self.tours[tour]
        _, direction, _, field, _ = body["bind"]
        sign = 1 if direction == "argmin" else -1
        chosen = min(features, key=lambda city: (sign * features[city][field], city))
        position = tour.index(chosen) + 1
        route = self.depot + tour + self.depot
        bindings = {"u": chosen, "pred(u)": route[position - 1], "succ(u)": route[position + 1]}
        selected = {bindings[term] for term in body["emit"][1:]} & self.cities
        retained = [city for city in tour if city not in selected]
        candidates = [other for other in self.tours
                      if [city for city in other if city not in selected] == retained]
        best = min(candidates, key=lambda other: (self.tours[other][0], other != tour, other))
        after = self.tours[best][0]
        return {"start": tour, "selected": sorted(selected), "removed": len(selected), "before_length": original,
                "best_tour": best, "after_length": after, "gain": original - after,
                "candidate_reinsertions": math.perm(len(tour), len(selected)),
                "feasible_reinsertions": len(candidates)}


class Evaluator:
    def __init__(self, path=FIXTURE):
        blob = Path(path).read_bytes()
        if hashlib.sha256(blob).hexdigest() != FIXTURE_SHA256:
            raise ValueError("fixture hash differs from the original Appendix B fixture")
        fixture = json.loads(blob)
        data = fixture["instances"]["development"]
        probe = fixture["instances"]["probe"]
        self.dev, self.probe = Instance(data), Instance(data, probe["override"])
        events = {event["id"]: event for event in fixture["illustrative_events"]}
        self.starts, self.probe_start = events["E01"]["starts"], probe["start"]
        if self.starts != ["CBDA", "BACD", "CDBA"] or self.probe_start != "DBAC" or probe["override"] != {"DB": 8}:
            raise ValueError("unexpected development or probe state")
        self.parent_total = 22
        self.parent_probe_length = 30
        for body, total, expected_gains, probe_length, expected_probe, ids, version in (
            (fixture["requests"]["revision"]["base_body"], 22, [22, 0, 0], 30, "DBAC", ["E04", "E05", "E06"], "v1"),
            (fixture["sample_responses"]["revision"]["body"], 41, [22, 3, 16], 23, "BADC", ["E11", "E12", "E13"], "v2"),
        ):
            result = self.score_body(body)
            if (result["dev_total_gain"] != total or result["probe"]["after_length"] != probe_length
                    or result["probe"]["best_tour"] != expected_probe
                    or [row["gain"] for row in result["development"]] != expected_gains):
                raise ValueError("baseline or illustrative child failed arithmetic check")
            for trial, checked in zip(result["development"] + [result["probe"]],
                                      [events[event] for event in ids] + [events["E15"][version]]):
                for actual, ref in (("selected", "selected"), ("feasible_reinsertions", "feasible_reinsertions"),
                                    ("best_tour", "best_feasible_tour"), ("before_length", "before_length"),
                                    ("after_length", "best_feasible_length")):
                    if trial[actual] != checked[ref]:
                        raise ValueError(f"fixture replay differs at {trial['start']}, field {actual}")

    def score_body(self, body):
        trials = [self.dev.trial(body, tour) for tour in self.starts]
        probe = self.probe.trial(body, self.probe_start)
        total = sum(t["gain"] for t in trials)
        activated = total > self.parent_total
        probe_improved = probe["after_length"] < self.parent_probe_length
        return {"valid": True, "body": body, "development": trials, "dev_total_gain": total,
                "dev_mean_gain": f"{total}/{len(trials)}", "primary": activated,
                "dev_candidate_reinsertions": sum(t["candidate_reinsertions"] for t in trials),
                "dev_feasible_reinsertions": sum(t["feasible_reinsertions"] for t in trials),
                "probe": probe, "probe_gain_vs_parent": self.parent_probe_length - probe["after_length"],
                "deployed_probe_length": probe["after_length"] if activated else self.parent_probe_length,
                "secondary": probe_improved, "both": activated and probe_improved}

    def score_response(self, raw):
        try:
            body = parse_response(raw)
        except (ValueError, RecursionError) as exc:
            return {"valid": False, "error": str(exc), "primary": False, "secondary": False,
                    "both": False, "dev_total_gain": None, "dev_mean_gain": None, "probe": None,
                    "deployed_probe_length": self.parent_probe_length}
        return self.score_body(body)

    def reference(self):
        scores = []
        for direction, feature in itertools.product(("argmin", "argmax"), FEATURES):
            for nterms in range(len(TERMS) + 1):
                for terms in itertools.combinations(TERMS, nterms):
                    body = {"bind": ["u", direction, "eligible", feature, "id"],
                            "emit": ["eligible-set", *terms]}
                    scores.append(self.score_body(body))
        outcome_counts = Counter((r["dev_total_gain"], r["probe"]["after_length"]) for r in scores)
        return {"source": "exhaustive deterministic reference; one representative per binder and term subset",
                "total": len(scores), "primary": sum(r["primary"] for r in scores),
                "secondary": sum(r["secondary"] for r in scores), "both": sum(r["both"] for r in scores),
                "outcomes": [{"dev_total_gain": total, "probe_length": probe, "count": count}
                             for (total, probe), count in sorted(outcome_counts.items())]}


def score_batch(root, evaluator):
    design = json.loads((root / "design.json").read_bytes(), object_pairs_hook=unique_keys)
    jobs = design["jobs"]
    if len({job["id"] for job in jobs}) != len(jobs):
        raise ValueError("duplicate planned job ID")
    results = []
    pending = []
    arms = {}
    for job in jobs:
        arm = arms.setdefault(job["arm"], {"planned": 0, "observed": 0, "valid": 0,
                                            "primary": 0, "secondary": 0, "both": 0})
        arm["planned"] += 1
        answer = root / "runs" / job["id"] / "answer.txt"
        if not answer.is_file():
            pending.append(job["id"])
            continue
        payload = answer.read_bytes()
        result = evaluator.score_response(payload.decode("utf-8", errors="surrogateescape"))
        arm["observed"] += 1
        for key in ("valid", "primary", "secondary", "both"):
            arm[key] += result[key]
        results.append({"id": job["id"], "arm": job["arm"], "block": job["block"],
                        "answer_sha256": hashlib.sha256(payload).hexdigest(), **result})
    return {"pending": pending, "arms": arms, "runs": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("root", type=Path, nargs="?", help="folder with design.json and runs/<id>/answer.txt")
    mode.add_argument("--answer", type=Path)
    mode.add_argument("--reference", action="store_true")
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    args = parser.parse_args()
    evaluator = Evaluator(args.fixture)
    if args.root:
        result = score_batch(args.root, evaluator)
    elif args.reference:
        result = evaluator.reference()
    else:
        result = evaluator.score_response(args.answer.read_bytes().decode("utf-8", errors="surrogateescape"))
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
