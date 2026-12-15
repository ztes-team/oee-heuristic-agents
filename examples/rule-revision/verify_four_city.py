"""Check the original four-city freezes, public receipts and stored scores offline."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def verify_phase(phase, slots):
    base = ROOT / phase
    for name, digest in load(base / "FREEZE.json")["sha256"].items():
        assert checksum((base / name).read_bytes()) == digest, name
    jobs = load(base / "design.json")["jobs"]
    scores = load(base / "results.json")
    assert len(jobs) == len(scores["runs"]) == slots
    published = {r["id"]: r for r in scores["runs"]}
    labels = set()
    for job in jobs:
        slot = job["id"]
        directory = base / "runs" / slot
        meta = load(directory / "meta.json")
        answer = (directory / "answer.txt").read_bytes()
        events = [json.loads(line) for line in (directory / "turn.jsonl").read_bytes().splitlines() if line.strip()]
        label = f"public-{phase}-{slot}"
        assert label not in labels
        labels.add(label)
        assert meta["status"] == "completed" and meta["attempt"] == 1 and not meta["error_events"]
        assert checksum((base / job["prompt"]).read_bytes()) == meta["prompt_sha256"]
        assert checksum(answer) == meta["answer_sha256"] == published[slot]["answer_sha256"]
        assert meta["thread_ids"] == [label] == [e["thread_id"] for e in events if e["type"] == "thread.started"]
        assert sum(e["type"] == "turn.started" for e in events) == 1
        items = [e["item"] for e in events if e["type"] == "item.completed"]
        assert len(items) == 1 and items[0]["type"] == "agent_message" and items[0]["text"].encode() == answer
        assert [e["usage"] for e in events if e["type"] == "turn.completed"] == meta["usage"]

    # The frozen scorer reads saved inputs and responses and prints its calculation.
    # It has no proposer or timing calls and writes no result files.
    evaluated = json.loads(subprocess.check_output(
        [sys.executable, "-B", str(base / "score.py"), str(base)]))
    assert not evaluated["pending"] and evaluated["arms"] == scores["arms"]
    for row in evaluated["runs"]:
        assert all(published[row["id"]][key] == value for key, value in row.items()), row["id"]
    return slots


if __name__ == "__main__":
    n = verify_phase("llm-context-pilot-v1", 15) + verify_phase("llm-context-pilot-v2", 5)
    print(f"Verified both freezes, all {n} published four-city receipts, and the original per-call scores.")
