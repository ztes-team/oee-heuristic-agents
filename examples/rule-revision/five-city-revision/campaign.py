"""Prepare or run the no-hint second revision of the five-city example."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
INSTRUCTION = ("Using only the supplied packet, return exactly one JSON object with body and "
               "cited_events as specified by the charter. Produce no extra keys, explanation or tool calls.")
PINNED = {
    "transport_runner.py": "5fb94c26d85692ab5463adac9a56217cb14abf136a3ba8bec69346d1da76749c",
    "reference.py": "234501da03189ccf0b0c0cdbdbe4452aea314524c158aa74902e40cac66a86a8",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def store(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Frozen file differs: {path.name}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data)


def prepare():
    for name, source_digest in PINNED.items():
        if digest((ROOT / name).read_bytes()) != source_digest:
            raise ValueError(f"Unexpected original source: {name}")
    packet = (ROOT / "packet.json").read_bytes()
    visible = json.loads(packet)
    if visible["hint"] is not None or [row["id"] for row in visible["events"]] != [
        "T1", "T2", "T3", "T4", "U1", "U2"
    ]:
        raise ValueError("Expected only the six declared no-hint development events.")
    prompt_path = "prompts/no-hint.txt"
    store(ROOT / prompt_path, INSTRUCTION.encode() + b"\n\n" + packet)
    jobs = [{"id": f"n{i:02}", "arm": "no-hint", "block": 1 if i <= 3 else 2,
             "prompt": prompt_path} for i in range(1, 6)]
    plan = {"model": "gpt-6.2-sol", "reasoning_effort": "low", "jobs": jobs,
            "protocol": "protocol.txt", "account": "Existing ChatGPT sign-in",
            "slots": "Five fresh one-turn ephemeral CLI sessions, dispatched in waves of three and two; "
                     "one proposal per slot. No campaign-level resampling or output repair.",
            "proposer_input": "Fixed neutral instruction and packet.json byte-for-byte, same for every slot. "
                              "No tools, other responses or evaluation queries."}
    store(ROOT / "design.json", json_bytes(plan))
    paths = ["protocol.txt", "language.py", "reference.py", "packet.json", prompt_path, "design.json",
             "campaign.py", "transport_runner.py", "verify_calls.py", "native.py", "evaluate.py", "make_packet.py"]
    sums = {name: digest((ROOT / name).read_bytes()) for name in paths}
    store(ROOT / "FREEZE.json", json_bytes({"sha256": sums}))
    print(f"Frozen five no-hint slots. Packet SHA-256 {sums['packet.json']}.")


def dispatch():
    import transport_runner

    for name in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL", "OPENAI_API_BASE"):
        os.environ.pop(name, None)
    cli = shutil.which("codex")
    if not cli:
        raise SystemExit("Codex CLI unavailable")
    status = subprocess.run([cli, "login", "status"], capture_output=True, text=True)
    if status.returncode or "Logged in using ChatGPT" not in (status.stdout + status.stderr).splitlines():
        raise SystemExit("ChatGPT login unavailable on the specified transport.")
    return transport_runner.main()


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        prepare()
    elif sys.argv[1:] == ["run"]:
        sys.exit(dispatch())
    else:
        raise SystemExit("Use prepare to freeze inputs or run to dispatch.")
