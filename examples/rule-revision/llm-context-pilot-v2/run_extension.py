"""Run the frozen follow-up only via an existing ChatGPT account sign-in."""
import os
import shutil
import subprocess
import sys

import runner


if __name__ == "__main__":
    for name in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL", "OPENAI_API_BASE"):
        os.environ.pop(name, None)
    codex = shutil.which("codex")
    if not codex:
        raise SystemExit("Codex CLI unavailable")
    status = subprocess.run([codex, "login", "status"], capture_output=True, text=True)
    if status.returncode or "Logged in using ChatGPT" not in (status.stdout + status.stderr).splitlines():
        raise SystemExit("ChatGPT login unavailable; no model calls made")
    print("Confirmed ChatGPT sign-in with API-key environment overrides removed.", flush=True)
    sys.exit(runner.main())
