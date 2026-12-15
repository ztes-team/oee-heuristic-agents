"""Prepare the five-city comparison, or dispatch its ten frozen requests."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "inputs"
ARMS = ("without-hint", "with-hint")
INSTRUCTION = ("Using only the supplied packet, return exactly one JSON object with body and "
               "cited_events as specified by the charter. Produce no extra keys, explanation or tool calls.")


def store(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise ValueError(f"Existing file differs: {path.name}")
    if not path.exists():
        path.write_bytes(data)


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def prepare():
    design_dir = ROOT.parent / "ontology-pattern-design"
    for name in ("packet-without-hint.json", "packet-with-hint.json", "judge_proposal.py",
                 "reference.py", "evaluator-only.json", "reference-trace.json", "native-summary.json"):
        store(INPUT / name, (design_dir / name).read_bytes())
    store(ROOT / "transport_runner.py", (ROOT.parent / "llm-context-pilot-v2" / "runner.py").read_bytes())
    payloads = []
    for arm in ARMS:
        packet = (INPUT / f"packet-{arm}.json").read_bytes()
        payloads.append(json.loads(packet))
        store(ROOT / "prompts" / f"{arm}.txt", INSTRUCTION.encode() + b"\n\n" + packet)
    if [obj.pop("hint") for obj in payloads] != [
        None, {"kind": "suggested_unordered_feature_pair", "fields": ["incoming", "outgoing"]}
    ] or payloads[0] != payloads[1]:
        raise ValueError("The treatment must vary only the specified hint")
    jobs = [{"id": f"{arm}-{i:02}", "arm": arm, "block": i, "prompt": f"prompts/{arm}.txt"}
            for i in range(1, 6) for arm in (ARMS if i % 2 else reversed(ARMS))]
    design = {"model": "gpt-6.2-sol", "reasoning_effort": "low", "jobs": jobs,
              "account": "Existing ChatGPT login", "eligibility": "One fresh ephemeral process per slot. "
              "One unmodified answer each. No selection or replacement of completed answers.",
              "gate": "Strict increases over the parent on both T1-T4 and W1-W2 under the frozen judge.",
              "measures": ["slot validity", "exact same rule as native ZTES", "activated",
                           "checked gain on T and W", "U1 and U2 outcomes per start and paired difference from ZTES",
                           "wall time and provider-reported tokens separately from move budget"],
              "budget": "One proposal per slot, two single-swap validation starts and two single-swap "
                        "post-activation starts for both sources; identical stored development records T1-T4. "
                        "A rejected swap retains the input. Rejected proposals retain the parent."}
    store(ROOT / "design.json", json_bytes(design))
    files = [*sorted(INPUT.iterdir()), *sorted((ROOT / "prompts").iterdir()),
             ROOT / "design.json", ROOT / "campaign.py", ROOT / "transport_runner.py"]
    sums = {f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in files if f.is_file()}
    store(ROOT / "FREEZE.json", json_bytes({"sha256": sums}))
    print("Prepared 10 slots, five independent blocks; two domain payloads differ only in hint.")


def dispatch():
    import transport_runner
    for name in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL", "OPENAI_API_BASE"):
        os.environ.pop(name, None)
    status = subprocess.run([shutil.which("codex") or "codex", "login", "status"],
                            capture_output=True, text=True)
    if status.returncode or "Logged in using ChatGPT" not in (status.stdout + status.stderr).splitlines():
        raise SystemExit("No ChatGPT login available for the specified transport.")
    return transport_runner.main()


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        prepare()
    elif sys.argv[1:] == ["run"]:
        sys.exit(dispatch())
    else:
        raise SystemExit("Expected prepare or run")
