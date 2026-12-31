"""AI tab's part of the scheduled run: scrape, Claude extras, health check, commit docs/ai/data.

scraper/daily.py calls update() after committing the international-organization data and before
pushing; it holds .cache/daily.lock and does the GitHub sync and push. update() never pulls,
merges or pushes, and commits only FILES (`git commit -- <paths>`).

    python -m aijobs.daily     # by hand: same, under the same lock; commits, never pushes

The scrape runs in a child process (python -m aijobs.run) that is killed after TIME_LIMIT, so the
push of the main run never waits longer than that. The child gets what is left of this process's
Claude token budget (scraper/llm.py), so the main run and the AI tab share one budget per day. A macOS notification reports AI sources that
have been failing for STALE_HOURS or whose count dropped by half, each once until it recovers.
"""
import fcntl
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from aijobs import run
from scraper import llm
from scraper.daily import LOCK, git, must, notify, problems

REPO = Path(__file__).resolve().parent.parent
FILES = ["docs/ai/data/jobs.json", "docs/ai/data/details.json", "docs/ai/data/zh.json", "docs/ai/data/depth.json"]
ALERTED = REPO / ".cache" / "alerted-ai.json"  # problems already notified, so each is shown once
TIME_LIMIT = 45 * 60  # seconds


def _scrape() -> None:
    """python -m aijobs.run in its own process group, killed with its claude calls at TIME_LIMIT."""
    left = 0 if llm.unavailable() else max(0, llm.TOKEN_BUDGET - llm.spent())
    env = dict(os.environ, CLAUDE_TOKEN_BUDGET=str(left))
    print(f"AI: Claude token budget for this run {left:,}")
    p = subprocess.Popen([sys.executable, "-m", "aijobs.run"], cwd=REPO, env=env, start_new_session=True)
    try:
        p.wait(timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        raise RuntimeError(f"AI scrape stopped after {TIME_LIMIT // 60} minutes")
    if p.returncode:
        raise RuntimeError(f"python -m aijobs.run exited {p.returncode}")


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def alert(found: dict) -> None:
    seen = set(json.loads(ALERTED.read_text())) if ALERTED.exists() else set()
    for org in sorted(set(found) - seen):
        print("alert:", found[org])
        notify("AI 岗位：" + found[org])
    ALERTED.write_text(json.dumps(sorted(found)))  # recovered sources may alert again later


def update() -> None:
    old = _load(run.DATA)
    _scrape()
    new = _load(run.DATA)
    if not new.get("jobs"):
        raise RuntimeError("docs/ai/data/jobs.json is missing or empty after the scrape")
    for f in FILES:  # never commit a file a killed run left half-written
        json.loads((REPO / f).read_text())
    alert(problems(old, new))
    must("add", "--", *FILES)
    if git("diff", "--cached", "--quiet", "--", *FILES).returncode == 0:
        print("AI: no data changes")
        return
    must("commit", "-m", f"Update AI jobs {new['updated'][:16]}Z", "--", *FILES)
    print("AI: committed")


if __name__ == "__main__":
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another run is in progress; skipped")
            sys.exit(0)
        update()
