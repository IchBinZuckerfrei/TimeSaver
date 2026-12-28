"""Claude through the local `claude` CLI (the user's Claude Code login), so no API key is needed.

Each call starts in an empty temporary directory with no tools, no MCP servers and no settings,
so only the prompt is sent. Replies are validated against a JSON schema by the CLI (--json-schema).
Same approach as ~/astro-daily/tldr.py.

Usage is capped per process (TOKEN_BUDGET, counted from the CLI's reported usage). The AI tab's
scrape runs in a child process; aijobs.daily passes it what is left of this process's budget, so a
daily run shares one budget; scraper.daily caps its own 国际组织 part at MAIN_SHARE of it. Once the budget is spent, or once
Claude answers without reaching the API (the user's usage limit, or a logged-out CLI), every later
call raises Stopped at once instead of starting the CLI. Callers leave those postings for the next
run without counting a failed try.
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

# Haiku for the bulk reads (experience, summary, languages, title translations): cheap and good enough.
MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")
FALLBACK = os.environ.get("CLAUDE_FALLBACK_MODEL", "claude-sonnet-5-5")  # when the main model declines or fails twice
TIMEOUT = 900  # seconds per call
TOKEN_BUDGET = int(os.environ.get("CLAUDE_TOKEN_BUDGET", "2000000"))  # per run; up to WORKERS calls may overshoot it
# scraper.daily lets its 国际组织 part use only this share of TOKEN_BUDGET, so the AI tab always gets the rest
MAIN_SHARE = float(os.environ.get("CLAUDE_MAIN_SHARE", "0.4"))

_lock = threading.Lock()
_spent = 0
_unavailable = ""  # why Claude can't be reached this run, once a call has shown it


class Stopped(Exception):
    """The call was not made: the run's token budget is spent, or Claude is unavailable."""


def spent() -> int:
    """Tokens used by this process so far."""
    return _spent


def unavailable() -> str:
    """Why Claude can't be reached this run (usage limit, logged out), or ''; unlike stopped(), not the budget."""
    return _unavailable


def stopped() -> str:
    """Why further calls would be refused, or ''."""
    if _unavailable:
        return _unavailable
    if _spent >= TOKEN_BUDGET:
        return f"token budget reached ({_spent:,} of {TOKEN_BUDGET:,})"
    return ""


def _tokens(out: dict, prompt: str) -> int:
    u = out.get("usage")
    if isinstance(u, dict):
        return sum(int(u.get(k) or 0) for k in ("input_tokens", "output_tokens",
                                                "cache_creation_input_tokens", "cache_read_input_tokens"))
    return 0 if out.get("duration_api_ms") == 0 else len(prompt) // 3


def _exe():
    found = shutil.which("claude")
    if found:
        return found
    local = Path.home() / ".local" / "bin" / "claude"
    return str(local) if local.exists() else None


def available() -> bool:
    return _exe() is not None


def _once(prompt: str, schema: dict, model: str, effort: str, timeout: int) -> dict:
    global _spent, _unavailable
    args = [_exe(), "-p", "--output-format", "json", "--tools", "", "--strict-mcp-config",
            "--setting-sources", "", "--no-session-persistence", "--model", model,
            "--effort", effort, "--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory(prefix="job-tracker-llm-") as empty:
        r = subprocess.run(args, input=prompt, cwd=empty, capture_output=True, text=True,
                           timeout=timeout)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        out = None
    if not isinstance(out, dict):
        raise RuntimeError(f"claude exited {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}")
    with _lock:
        _spent += _tokens(out, prompt)
    msg = str(out.get("result") or out.get("subtype") or r.stderr or "").strip()[:300]
    if r.returncode != 0 or out.get("is_error"):
        if out.get("duration_api_ms") == 0 and not out.get("total_cost_usd"):  # never reached the API
            with _lock:
                _unavailable = f"Claude unavailable: {msg}"
            raise Stopped(_unavailable)
        raise RuntimeError(f"claude exited {r.returncode}: {msg}")
    data = out.get("structured_output")
    if not isinstance(data, dict):
        raise RuntimeError(msg or "no structured output")
    return data


def ask_json(prompt: str, schema: dict, effort: str = "medium", timeout: int = TIMEOUT) -> dict:
    """One schema-valid reply; a failure or refusal is retried once, then once on the fallback model.
    Raises Stopped, without retrying, when the budget is spent or Claude is unavailable."""
    err = None
    for model in (MODEL, MODEL, FALLBACK):
        why = stopped()
        if why:
            raise Stopped(why)
        try:
            return _once(prompt, schema, model, effort, timeout)
        except Stopped:
            raise
        except Exception as e:  # includes timeouts
            err = e
    raise err
