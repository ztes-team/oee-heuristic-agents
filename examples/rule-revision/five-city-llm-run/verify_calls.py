"""Verify archived call identities, one-turn event streams, inputs and unmodified answers offline."""
import hashlib
import json
from pathlib import Path

from transport_runner import operational_items


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    root = Path(__file__).resolve().parent
    for path, expected in json.loads((root / "FREEZE.json").read_bytes())["sha256"].items():
        assert digest((root / path).read_bytes()) == expected, path
    jobs = json.loads((root / "design.json").read_bytes())["jobs"]
    seen = set()
    for job in jobs:
        folder = root / "runs" / job["id"]
        meta = json.loads((folder / "meta.json").read_bytes())
        assert (meta["id"], meta["status"], meta["attempt"], meta["exit_code"]) == (job["id"], "completed", 1, 0)
        assert not meta["error_events"]
        prompt = (folder / "stdin.txt").read_bytes()
        assert prompt == (root / job["prompt"]).read_bytes() and digest(prompt) == meta["prompt_sha256"]
        events = [json.loads(line) for line in (folder / "stdout.jsonl").read_bytes().splitlines() if line.strip()]
        starts = [e["thread_id"] for e in events if e["type"] == "thread.started"]
        assert len(starts) == 1 and starts == meta["thread_ids"] and starts[0] not in seen
        seen.add(starts[0])
        assert sum(e["type"] == "turn.started" for e in events) == 1
        assert [e["usage"] for e in events if e["type"] == "turn.completed"] == meta["usage"] and len(meta["usage"]) == 1
        assert all(item["type"] in {"reasoning", "agent_message"} for item in operational_items(events))
        outputs = [e["item"]["text"] for e in events if e["type"] == "item.completed" and e["item"]["type"] == "agent_message"]
        answer = (folder / "answer.txt").read_bytes()
        assert len(outputs) == 1 and outputs[0].encode() == answer and digest(answer) == meta["answer_sha256"]
    assert len(seen) == len(jobs) == 10
    print("Verified ten distinct one-turn sessions, exact frozen prompts, raw answers, usage and absence of tool actions.")


if __name__ == "__main__":
    main()
