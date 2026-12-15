"""Construct the revision from six observations in native ZTES, then replay the trace."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import language as rule_language


ROOT = Path(__file__).resolve().parent
SUPPORT = ROOT / "native-support"
if not SUPPORT.is_dir():
    SUPPORT = ROOT.parent / "ontology-pattern-design"
KERNEL = ROOT / "kernel"
if not (KERNEL / "ztes").is_dir():
    KERNEL = ROOT.parent / "ztes-replay-lab"
KERNEL = Path(os.environ.get("ZTES_SOURCE", KERNEL)).resolve()
sys.path[:0] = [str(SUPPORT), str(KERNEL)]
from native_demo import PAIRED, before, binding, check_paired, check_state, edge, library, spec, trial
from reference import ARC_BY_OFFSET, DEADLINE, VERTICES
from ztes.model.validation import problems
from ztes.service import AbstractionService
from ztes.substrate import events, replay
from ztes.substrate.store import MemoryStore
from ztes.substrate.z0 import ADMITTED, Z0


IDS = ["T1", "T2", "T3", "T4", "U1", "U2"]


def run(packet_path, output_dir):
    raw_packet = packet_path.read_bytes()
    packet = json.loads(raw_packet)
    if packet["hint"] is not None or [r["id"] for r in packet["events"]] != IDS:
        raise ValueError("Expected the frozen six-event no-hint information set")
    store = MemoryStore()
    ztes = Z0(store, {name: AbstractionService(store, name)
                      for name in ("paired-observation", "revision-packet", "revision-synthesis")})

    def install(name, criterion, ontology, inputs=None, constants=None,
                criterion_library="", ontology_library="", output="json"):
        judge = spec(name, "criterion", criterion, inputs, constants, criterion_library, output)
        producer = spec(name, "ontology", ontology, inputs, constants, ontology_library, output)
        assert not problems(judge), (name, problems(judge))
        assert ztes.admit_criterion(judge) == ADMITTED
        producer["criterion"] = events.addr(judge)
        assert not problems(producer), (name, problems(producer))
        assert ztes.admit_ontology(producer) == ADMITTED

    def execute(name, observation=None):
        status, value = ztes.execute(name, occurrence=observation)
        if status != ADMITTED:
            raise RuntimeError((name, status, value))
        return value

    state_model = {"vertices": VERTICES, "cost": list(ARC_BY_OFFSET), "deadlines": DEADLINE}
    install("paired-observation",
            "len(seen)<len(IDS) and candidate['id']==IDS[len(seen)] and check_paired(candidate,M)",
            None, binding("seen", "paired-observation", "all"), {"IDS": IDS, "M": state_model},
            criterion_library=library(edge, before, trial, check_state, check_paired), output=PAIRED)

    fixed = {k: v for k, v in packet.items() if k not in ("events", "current_state")}
    rebuilt = ("{**FIXED,'events':rows,'current_state':rows[-1]['before']}"
               if "current_state" in packet else "{**FIXED,'events':rows}")
    install("revision-packet", "candidate==" + rebuilt + " if len(rows)==len(IDS) else False",
            rebuilt + " if len(rows)==len(IDS) else None", binding("rows", "paired-observation", "all"),
            {"FIXED": fixed, "IDS": IDS})

    compact_library = library(rule_language.atoms, rule_language.rules, rule_language.test_value,
                              rule_language.choose, rule_language.score)
    synthesis_library = compact_library + "\n\n" + library(rule_language.synthesize)
    criterion = ("candidate['body'] in rules(p['charter']['grammar']['field_order'])"
                 " and candidate['cited_events']==[e['id'] for e in p['events']]"
                 " and candidate['total_gain']==score(candidate['body'],p['events'])"
                 " and candidate['parent_gain']==score(p['parent']['body'],p['events'])"
                 " if p else False")
    install("revision-synthesis", criterion, "synthesize(p) if p else None",
            binding("p", "revision-packet"), criterion_library=compact_library,
            ontology_library=synthesis_library)

    for row in packet["events"]:
        execute("paired-observation", row)
    assert execute("revision-packet") == packet
    candidate = execute("revision-synthesis")
    assert candidate == rule_language.synthesize(packet)
    trace = list(ztes.prefix())
    errors = replay.verify(trace)
    if errors:
        raise RuntimeError(errors)
    output_dir.mkdir(parents=True, exist_ok=True)
    sources = {p.relative_to(KERNEL).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted((KERNEL / "ztes").rglob("*.py"))}
    summary = {**candidate, "development_gain": candidate["total_gain"],
               "parent_development_gain": candidate["parent_gain"], "full_replay_errors": errors,
               "scope": "Native paired-observation checks, visible packet construction, rule synthesis "
                        "and development scoring. Promotion and held-out tour scoring are separate.",
               "packet_sha256": hashlib.sha256(raw_packet).hexdigest(),
               "kernel_python_sources_sha256": hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest(),
               "event_count": len(trace), "final_event_sha256": events.addr(trace[-1]),
               "occurrences": [{"id": e["coord"]["n"], "abstraction": e["coord"]["abstraction"],
                                "event_sha256": events.addr(e)} for e in trace if e["coord"]["kind"] == "exec"]}
    (output_dir / "native.jsonl").write_bytes(b"".join(
        (json.dumps(e, sort_keys=True, separators=(",", ":")) + "\n").encode() for e in trace))
    (output_dir / "native-result.json").write_bytes((json.dumps(summary, indent=2) + "\n").encode())
    print(json.dumps({k: summary[k] for k in ("body", "development_gain", "parent_development_gain",
                                              "event_count", "full_replay_errors")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=ROOT / "packet.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT)
    args = parser.parse_args()
    run(args.packet, args.output_dir)
