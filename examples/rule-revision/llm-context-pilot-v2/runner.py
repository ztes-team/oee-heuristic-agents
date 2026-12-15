"""Run the frozen, three-arm experiment with separate ephemeral Codex sessions."""
import concurrent.futures
import hashlib
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parent
POLICY = (
    "Answer the user's task using only information in the current user message. "
    "Return the requested answer directly. Do not use any tools, files, internet, "
    "memory, or external context."
)
DISABLED = (
    "shell_tool", "unified_exec", "apps", "plugins", "remote_plugin", "browser_use",
    "browser_use_external", "computer_use", "image_generation", "view_image",
    "code_mode", "code_mode_host", "hooks", "memories", "multi_agent",
    "multi_agent_v2", "tool_suggest", "skill_search", "sleep_tool", "goals",
)
CONFIG = (
    "include_environment_context=false", "include_environment_context_time=false",
    "include_permissions_instructions=false", "include_apps_instructions=false",
    "include_collaboration_mode_instructions=false", "project_doc_max_bytes=0",
    'history.persistence="none"', 'web_search="disabled"',
)


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def utc():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_events(body):
    events = []
    for line in body.splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events


def operational_items(events):
    """Startup notifications precede the turn and are not model actions."""
    started = False
    for event in events:
        if event["type"] == "turn.started":
            started = True
        elif event["type"] in {"item.started", "item.updated", "item.completed"}:
            item = event["item"]
            if not started and item.get("type") == "error" and item.get("message", "").startswith(
                ("Under-development features enabled:", "Code Mode is unavailable because")
            ):
                continue
            yield item


def recover_recorded(job, folder):
    metadata = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    events = read_events((folder / "stdout.jsonl").read_bytes())
    items = list(operational_items(events))
    if (metadata["exit_code"] != 0 or len(metadata["usage"]) != 1
        or [item["type"] for item in items] != ["agent_message"]
        or metadata["prompt_sha256"] != sha((ROOT / job["prompt"]).read_bytes())):
        raise ValueError("Cannot recover this recording without manual review")
    answer = items[0]["text"].encode("utf-8")
    if metadata["status"] == "completed":
        if (folder / "answer.txt").read_bytes() != answer or metadata["answer_sha256"] != sha(answer):
            raise ValueError("Stored answer differs from the recorded CLI event")
        return metadata
    (folder / "answer.txt").write_bytes(answer)
    metadata["audit_note"] = "Recovered the original completed turn after classifying two CLI startup notifications; no new model call."
    metadata["status"] = "completed"
    metadata["answer_sha256"] = sha(answer)
    metadata.pop("error", None)
    dump(folder / "meta.json", metadata)
    print(job["id"], "verified saved response", flush=True)
    return metadata


def run_job(job, command, cwd, env):
    prompt = (ROOT / job["prompt"]).read_bytes()
    folder = ROOT / "runs" / job["id"]
    if folder.exists():
        return recover_recorded(job, folder)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "stdin.txt").write_bytes(prompt)
    metadata = {
        "id": job["id"], "arm": job["arm"], "block": job["block"], "utc_start": utc(),
        "prompt_sha256": sha(prompt), "prompt_bytes": len(prompt), "attempt": 1,
        "cli": "codex exec", "model": "gpt-6.2-sol", "reasoning_effort": "low",
    }
    start = time.monotonic()
    raw_out = raw_err = b""
    try:
        result = subprocess.run(command, cwd=cwd, env=env, input=prompt, capture_output=True,
                                timeout=210, check=False)
        raw_out, raw_err = result.stdout, result.stderr
        metadata["exit_code"] = result.returncode
        events = read_events(raw_out)
        metadata["event_types"] = [event.get("type") for event in events]
        items = [event.get("item", {}) for event in events
                 if event.get("type") in {"item.started", "item.completed", "item.updated"}]
        metadata["item_types"] = [item.get("type") for item in items]
        metadata["thread_ids"] = [event.get("thread_id") for event in events
                                  if event.get("type") == "thread.started"]
        metadata["usage"] = [event.get("usage") for event in events
                             if event.get("type") == "turn.completed"]
        messages = [event["item"]["text"] for event in events
                    if event.get("type") == "item.completed"
                    and event["item"].get("type") == "agent_message"]
        metadata["message_count"] = len(messages)
        unexpected_items = [item for item in operational_items(events)
                            if item.get("type") not in {"agent_message", "reasoning"}]
        errors = [event for event in events if event.get("type") in {"error", "turn.failed"}]
        metadata["error_events"] = errors
        if result.returncode or unexpected_items or len(messages) != 1 or len(metadata["usage"]) != 1:
            raise ValueError("Invalid session; see event types, exit code and diagnostics")
        answer = messages[0].encode("utf-8")
        metadata["answer_sha256"] = sha(answer)
        (folder / "answer.txt").write_bytes(answer)
        metadata["status"] = "completed"
    except subprocess.TimeoutExpired as error:
        raw_out, raw_err = error.stdout or b"", error.stderr or b""
        metadata.update(status="timeout", error="210-second per-process timeout")
    except (ValueError, OSError, KeyError, TypeError) as error:
        metadata.update(status="failed", error=str(error))
    finally:
        (folder / "stdout.jsonl").write_bytes(raw_out)
        (folder / "stderr.txt").write_bytes(raw_err)
        metadata.update(utc_end=utc(), seconds=round(time.monotonic() - start, 3))
        dump(folder / "meta.json", metadata)
    print(job["id"], metadata["status"], flush=True)
    return metadata


def main():
    freeze = json.loads((ROOT / "FREEZE.json").read_text(encoding="utf-8"))
    for path, expected in freeze["sha256"].items():
        if sha((ROOT / path).read_bytes()) != expected:
            raise ValueError(f"Frozen input changed: {path}")
    design = json.loads((ROOT / "design.json").read_text(encoding="utf-8"))
    if (design["model"], design["reasoning_effort"]) != ("gpt-6.2-sol", "low"):
        raise ValueError("Unexpected model configuration")
    codex = shutil.which("codex")
    if not codex:
        raise ValueError("Codex CLI unavailable")
    version = subprocess.check_output([codex, "--version"], text=True).strip()
    (ROOT / "runs").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ontology-pilot-") as temporary:
        workspace = Path(temporary) / "empty"
        workspace.mkdir()
        policy = Path(temporary) / "instructions.txt"
        policy.write_text(POLICY, encoding="utf-8")
        command = [codex, "-a", "never", "exec", "--ephemeral", "--ignore-user-config",
                   "--ignore-rules", "--skip-git-repo-check", "--json", "--color", "never",
                   "-s", "read-only", "-m", design["model"]]
        for setting in (*CONFIG, 'model_reasoning_effort="low"',
                        f"model_instructions_file={json.dumps(policy.as_posix())}"):
            command.extend(["-c", setting])
        for feature in DISABLED:
            command.extend(["--disable", feature])
        for feature in ("skip_host_skill_discovery", "omit_skill_descriptions"):
            command.extend(["--enable", feature])
        command.append("-")
        env = os.environ.copy()
        for key in ("CODEX_THREAD_ID", "CODEX_TURN_ID", "CODEX_THREAD_SOURCE"):
            env.pop(key, None)
        public_args = [x.replace(policy.as_posix(), "<policy-file>") for x in command[1:]]
        manifest = ROOT / "runs" / "transport.json"
        transport = {
            "utc_start": utc(), "cli_version": version, "arguments": public_args,
            "base_instructions": POLICY, "fork_or_resume": False, "concurrency": 3,
            "workspace": "same empty directory outside the project; not in model context",
            "client_retry_policy": "one process per job; no campaign-level resampling",
            "temperature": "provider default; not adjustable on this transport",
            "campaign_sha256": sha((ROOT / "design.json").read_bytes()),
        }
        if not manifest.exists():
            dump(manifest, transport)
        else:
            prior = json.loads(manifest.read_text(encoding="utf-8"))
            if any(prior[key] != transport[key] for key in ("arguments", "cli_version", "campaign_sha256", "base_instructions")):
                raise ValueError("Transport changed since the first recorded block")
        has_failures = False
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            for _, block in itertools.groupby(design["jobs"], key=lambda item: item["block"]):
                results = [pool.submit(run_job, job, command, workspace, env) for job in block]
                finished = [result.result() for result in results]
                has_failures |= any(item["status"] != "completed" for item in finished)
                if all(item["status"] != "completed" for item in finished):
                    print("Stopped after an entire block of failures.", file=sys.stderr)
                    return 1
    return int(has_failures)


if __name__ == "__main__":
    sys.exit(main())
