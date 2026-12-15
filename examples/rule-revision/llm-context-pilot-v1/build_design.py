"""Materialize the three nested views of the four-city example before sampling."""
import hashlib
import json
from pathlib import Path
from random import Random

root = Path(__file__).resolve().parent
src = root.parent / "llm-ontology-context-example.json"
fixture = json.loads(src.read_bytes())
revision = fixture["requests"]["revision"]
events = fixture["illustrative_events"][:9]
assert [e["id"] for e in events] == [f"E{i:02}" for i in range(9)]
arms = ["aggregate", "linked", "history"]
instruction = (
    "Propose one executable revision of the active selector to improve its checked score. "
    "Use only the following packet. Return exactly one JSON object with target, base_version "
    "and body as specified in the contract. All grammar tokens are JSON strings. "
    "Do not use tools or include explanations.\n"
)
packet = {
    "as_of": "E08",
    "contract_version": "K1",
    "contract": revision["contract"],
    "target": "repair.select",
    "base_version": revision["base_version"],
    "base_body": revision["base_body"],
    "current_state": revision["visible_state"]["development_view"],
    "parent_score": {"development_starts": 3, "mean_gain": "22/3"},
}
(root / "prompts").mkdir(exist_ok=True)
for arm in arms:
    if arm == "linked":
        packet["linked_parent_trials"] = revision["diagnosis"]["checked_outcomes"]
    if arm == "history":
        # These are the referenced public boundary inputs and the entire event prefix.
        # The evaluator's matrix and the E09+ responses and probe stay private.
        cold = dict(fixture["requests"]["cold"])
        assert cold.pop("contract") == packet["contract"]
        cold["contract_ref"] = "packet.contract"
        packet["requests.cold"] = cold
        packet["events"] = events
    data = instruction + json.dumps(packet, ensure_ascii=True, separators=(",", ":")) + "\n"
    assert "E09" not in data and "DBAC" not in data and "unexplored effect" not in data
    (root / "prompts" / (arm + ".txt")).write_bytes(data.encode("utf-8"))

rng = Random(20261208)
jobs = []
for block in range(1, 6):
    order = rng.sample(arms, len(arms))
    jobs.extend({"id": f"b{block:02}-{arm}", "block": block, "arm": arm,
                 "prompt": f"prompts/{arm}.txt"} for arm in order)
design = {
    "model": "gpt-6.2-sol", "reasoning_effort": "low", "jobs": jobs,
    "fixture_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
    "purpose": "Exploratory repetition on one fixed four-city example. No task-specific weight updates.",
    "sampling": "Five blocks, one fresh call per arm per block; within-block order randomized with seed 20261208. No continuation, answer repair, resampling invalid proposals or feedback between calls. Retry only a transport failure with no model answer; retain the audit.",
    "isolation": "Each proposer gets only its arm prompt and a common role environment. No access to the evaluator, files, other sessions, worked child or post-E08 events. Treat any substantive tool use or external case data as a protocol deviation and report it. If unavailable through CLI, use fresh no-history instances of the same model and disclose the transport.",
    "views": "Every arm receives identical K1, parent v1, current city rows and mean 22/3. Linked adds the three E08 parent-trial projections. History additionally resolves the cold request and all authorized recorded events E00-E08 including the individual checks. The private evaluator is outside the proposer history.",
    "primary": "Count a success only for valid outputs with development gain summed over three starts strictly greater than 22. Invalid model answers count as failures.",
    "secondary": "On the untouched DBAC probe with DB=8, separately count final length strictly below the parent length 30, and successes on both criteria.",
    "interpretation": "Report the first nested arm with any primary improvement, and the first with at least four primary improvements out of five. Also give individual gains, median of valid outputs, number of selected cities and reinsertion work. These thresholds describe the observed calls on this fixture; no general requirement, noninferiority or cost-effectiveness claims.",
}
(root / "design.json").write_bytes((json.dumps(design, indent=2) + "\n").encode())
