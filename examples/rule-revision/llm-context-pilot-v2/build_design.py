"""Freeze the no-feedback extension before sending any requests."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import shutil

root = Path(__file__).resolve().parent
original = root.parent / "llm-context-pilot-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


if (root / "FREEZE.json").exists():
    raise RuntimeError("An extension protocol has already been frozen.")

source = (original / "prompts" / "aggregate.txt").read_bytes()
old_freeze = json.loads((original / "FREEZE.json").read_bytes())
assert digest(source) == old_freeze["sha256"]["prompts/aggregate.txt"]
head, payload = source.split(b"\n", 1)
packet = json.loads(payload)
assert packet.pop("parent_score") == {"development_starts": 3, "mean_gain": "22/3"}
assert list(packet) == ["as_of", "contract_version", "contract", "target", "base_version", "base_body", "current_state"]
suffix = b',"parent_score":{"development_starts":3,"mean_gain":"22/3"}'
assert source.endswith(suffix + b"}\n") and source.count(suffix) == 1
prompt = source.replace(suffix, b"")
assert prompt == head + b"\n" + json.dumps(packet, ensure_ascii=True, separators=(",", ":")).encode("utf-8") + b"\n"
assert all(s not in prompt for s in (b"22/3", b"parent_score", b"checked_outcomes", b"DBAC", b"E09"))
dest = root / "prompts" / "no_feedback.txt"
dest.parent.mkdir(exist_ok=True)
dest.write_bytes(prompt)
old_design = json.loads((original / "design.json").read_bytes())
for n in ["score.py", "runner.py"]:
    shutil.copyfile(original / n, root / n)

settings = {
    "amendment": "Consecutive five-call no-feedback extension on the same four-city fixture. This arm was added after all 15 original proposals and their outcomes were known. The first experiment had 5/5 strict improvements in each of the original three arms.",
    "model": old_design["model"], "reasoning_effort": old_design["reasoning_effort"],
    "fixture_sha256": old_design["fixture_sha256"],
    "view": "Exact original aggregate prompt after deleting only its top-level parent_score member. Retains the criterion definition, parent body, city rows and generic cards. No realized score or past trial outcomes are supplied.",
    "prompt_delta": {"compared_to_sha256": digest(source), "new_sha256": digest(prompt),
                     "only_removed_utf8_bytes": suffix.decode(), "removed_byte_count": len(suffix)},
    "jobs": [{"id": f"e{i:02}-no_feedback", "block": i, "arm": "no_feedback",
              "prompt": "prompts/no_feedback.txt"} for i in range(1, 6)],
    "sampling": "Use the original CLI transport with ChatGPT authentication and the same defaults. Five separate ephemeral sessions; run sequentially. One response per slot, no re-query, reply repair, invalid-output replacement, model switching or additional calls. Authentication is checked with API-key overrides removed.",
    "primary": old_design["primary"], "secondary": old_design["secondary"],
    "interpretation": old_design["interpretation"],
}
(root / "design.json").write_bytes(encode(settings))
frozen = ["design.json", "prompts/no_feedback.txt", "score.py", "runner.py", "run_extension.py", "build_design.py"]
assert digest((root / "score.py").read_bytes()) == old_freeze["sha256"]["score.py"]
freeze = {
    "utc": datetime.now(timezone.utc).isoformat(), "sha256": {n: digest((root / n).read_bytes()) for n in frozen},
    "source_design_sha256": digest((original / "design.json").read_bytes()),
    "source_freeze_sha256": digest((original / "FREEZE.json").read_bytes()),
}
(root / "FREEZE.json").write_bytes(encode(freeze))
print(f"Frozen {len(prompt)} bytes; removed exactly {len(suffix)} bytes. {freeze['utc']}")
