"""The local scheduled run (launchd, 8:00 and 20:00): pull, scrape with Claude extras, check
source health, commit the data and push it to GitHub (Pages serves docs/).

    python -m scraper.daily             # what launchd runs
    python -m scraper.daily --no-push   # everything except the push, for testing

Claude is reached through the local `claude` CLI (scraper/llm.py). A macOS notification reports
sources that have been failing for STALE_HOURS or whose count dropped by half, each once until
it recovers, and any run that crashes.
"""
import fcntl
import json
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from scraper import run

REPO = Path(__file__).resolve().parent.parent
LOCK = REPO / ".cache" / "daily.lock"
ALERTED = REPO / ".cache" / "alerted.json"  # problems already notified, so each is shown once
FILES = ["docs/data/jobs.json", "docs/data/details.json", "docs/data/zh.json"]
STALE_HOURS = 48
MIN_COUNT = 6  # a drop is only reported for sources that had at least this many postings


def git(*args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)


def must(*args) -> str:
    r = git(*args)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout.strip()


def notify(text: str) -> None:
    # json.dumps(ensure_ascii=False) yields a string literal AppleScript accepts (\" \\ \n escapes)
    script = f"display notification {json.dumps(text, ensure_ascii=False)} with title \"岗位追踪\""
    subprocess.run(["osascript", "-e", script], check=False)


def _hours_since(at: str) -> float:
    t = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - t).total_seconds() / 3600


def problems(old: dict, new: dict) -> dict:
    """{org: message} for sources failing for STALE_HOURS or that lost half their postings."""
    out = {}
    for org, s in new["sources"].items():
        if not s["ok"]:
            last = s.get("last_ok")
            if not last or _hours_since(last) >= STALE_HOURS:
                since = f"{_hours_since(last) / 24:.0f} 天" if last else "一直"
                out[org] = f"{org} 抓取失败（{since}）：{(s.get('error') or '')[:80]}"
            continue
        before = old.get("sources", {}).get(org, {}).get("count", 0)
        if before >= MIN_COUNT and s["count"] < before / 2:
            out[org] = f"{org} 岗位数从 {before} 降到 {s['count']}"
    return out


def alert(found: dict) -> None:
    seen = set(json.loads(ALERTED.read_text())) if ALERTED.exists() else set()
    for org in sorted(set(found) - seen):
        print("alert:", found[org])
        notify(found[org])
    ALERTED.write_text(json.dumps(sorted(found)))  # recovered sources may alert again later


def main(argv) -> None:
    push = "--no-push" not in argv
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another run is in progress; skipped")
            return
        print(f"== {datetime.now():%Y-%m-%d %H:%M} daily run")
        must("pull", "--rebase", "--autostash")
        old = json.loads(run.DATA.read_text()) if run.DATA.exists() else {}
        run.main([])
        new = json.loads(run.DATA.read_text())
        alert(problems(old, new))

        must("add", *FILES)
        if git("diff", "--cached", "--quiet").returncode == 0:
            print("no data changes")
            return
        must("commit", "-m", f"Update jobs {new['updated'][:16]}Z", "--", *FILES)
        if not push:
            print("committed; not pushed (--no-push)")
            return
        if git("push").returncode:  # the remote moved on: rebase once and retry
            must("pull", "--rebase", "--autostash")
            must("push")
        print("pushed")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:
        traceback.print_exc()
        notify(f"运行出错：{type(e).__name__}: {e}"[:200])
        sys.exit(1)
