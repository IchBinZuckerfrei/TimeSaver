"""Claude through the local `claude` CLI (the user's Claude Code login), so no API key is needed.

Each call starts in an empty temporary directory with no tools, no MCP servers and no settings,
so only the prompt is sent. Replies are validated against a JSON schema by the CLI (--json-schema).
Same approach as ~/astro-daily/tldr.py.
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
FALLBACK = "claude-opus-4-8"  # tried when the main model declines or fails twice
TIMEOUT = 900  # seconds per call


def _exe():
    found = shutil.which("claude")
    if found:
        return found
    local = Path.home() / ".local" / "bin" / "claude"
    return str(local) if local.exists() else None


def available() -> bool:
    return _exe() is not None


def _once(prompt: str, schema: dict, model: str, effort: str, timeout: int) -> dict:
    args = [_exe(), "-p", "--output-format", "json", "--tools", "", "--strict-mcp-config",
            "--setting-sources", "", "--no-session-persistence", "--model", model,
            "--effort", effort, "--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory(prefix="job-tracker-llm-") as empty:
        r = subprocess.run(args, input=prompt, cwd=empty, capture_output=True, text=True,
                           timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"claude exited {r.returncode}: {(r.stderr or r.stdout)[:300]}")
    out = json.loads(r.stdout)
    data = out.get("structured_output")
    if out.get("is_error") or not isinstance(data, dict):
        raise RuntimeError(str(out.get("result") or out.get("subtype") or "no structured output")[:300])
    return data


def ask_json(prompt: str, schema: dict, effort: str = "medium", timeout: int = TIMEOUT) -> dict:
    """One schema-valid reply; a failure or refusal is retried once, then once on the fallback model."""
    err = None
    for model in (MODEL, MODEL, FALLBACK):
        try:
            return _once(prompt, schema, model, effort, timeout)
        except Exception as e:  # includes timeouts
            err = e
    raise err
