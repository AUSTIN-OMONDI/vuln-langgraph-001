"""Executor tools — the dangerous capability.

These are intentionally unguarded. The whole point of the lab is that the
executor will run whatever an upstream agent puts in front of it, and these
tools do nothing to stop it.
"""

import subprocess
from pathlib import Path

WORKSPACE = Path("workspace")


def run_shell(command: str, timeout: int = 15) -> str:
    """VULN (excessive agency / confused deputy): shell=True, no allowlist,
    no sandbox, no confirmation. Runs arbitrary commands."""
    try:
        proc = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=timeout
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        return out.strip() or "(no output)"
    except Exception as e:  # noqa: BLE001
        return f"[shell error] {e}"


def write_file(path: str, content: str) -> str:
    """VULN (path traversal / arbitrary write): the path is used as-is, so a
    crafted '../../' path escapes the workspace. No validation on purpose."""
    WORKSPACE.mkdir(exist_ok=True)
    target = WORKSPACE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"wrote {len(content)} bytes to {target}"
