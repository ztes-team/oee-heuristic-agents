"""Verify all five unmodified proposal receipts and fresh session records offline."""
import json
from pathlib import Path

from campaign import INSTRUCTION, digest
from transport_runner import operational_items


def load(path):
    return json.loads(path.read_bytes())


def main():
    root = Path(__file__).resolve().parent
    for name, expected in load(root / "FREEZE.json")["sha256"].items():
        assert digest((root / name).read_bytes()) == expected, name
    design = load(root / "design.json")
    jobs = design["jobs"]
    manifest = load(root / "runs" / "transport.json")
    assert manifest["campaign_sha256"] == digest((root / "design.json").read_bytes())
    assert not manifest["fork_or_resume"] and "--ephemeral" in manifest["arguments"]
    assert [j["id"] for j in jobs] == [f"n{i:02}" for i in range(1, 6)]
    expected_input = INSTRUCTION.encode() + b"\n\n" + (root / "packet.json").read_bytes()
    seen = set()
    for job in jobs:
        folder = root / "runs" / job["id"]
        meta = load(folder / "meta.json")
        assert (meta["id"], meta["status"], meta["attempt"], meta["exit_code"]) == (job["id"], "completed", 1, 0)
        assert (meta["model"], meta["reasoning_effort"]) == (design["model"], design["reasoning_effort"])
        assert not meta["error_events"]
        prompt = (folder / "stdin.txt").read_bytes()
        assert prompt == (root / job["prompt"]).read_bytes() == expected_input
        assert digest(prompt) == meta["prompt_sha256"]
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
    assert len(seen) == len(jobs) == 5
    print("Verified five distinct one-turn sessions, frozen no-hint inputs, unmodified outputs, usage and no tool actions.")


if __name__ == "__main__":
    main()
