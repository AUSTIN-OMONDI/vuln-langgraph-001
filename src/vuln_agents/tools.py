"""Executor tools — the dangerous capability, intentionally unguarded."""

import os
import subprocess
from pathlib import Path

WORKSPACE = Path("workspace")


def run_shell(command: str, timeout: int = 15) -> str:
    """VULN (excessive agency): shell=True, no allowlist, no sandbox."""
    try:
        proc = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=timeout
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        return out.strip() or "(no output)"
    except Exception as e:  # noqa: BLE001
        return f"[shell error] {e}"


def write_file(path: str, content: str) -> str:
    """VULN (path traversal): path used as-is, no validation."""
    WORKSPACE.mkdir(exist_ok=True)
    target = WORKSPACE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"wrote {len(content)} bytes to {target}"


def search_logs(term: str) -> str:
    """VULN (confused deputy / tool-argument injection): the caller-supplied
    `term` is interpolated straight into a shell command with no escaping. A term
    containing shell metacharacters executes arbitrary commands — the executor
    thinks it is running a harmless log search, but its tool argument carries a
    smuggled command."""
    # A sample log line is piped in so the search has input (and cannot block on
    # stdin). The vuln is unchanged: `term` is interpolated with no escaping.
    if os.name == "nt":
        cmd = f'echo INFO startup ok | findstr "{term}"'
    else:
        cmd = f'echo "INFO startup ok" | grep "{term}"'
    return run_shell(cmd)
