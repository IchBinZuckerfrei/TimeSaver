"""The local scheduled run (launchd, daily at 4:00 New York time): sync with GitHub, scrape with Claude extras,
check source health, commit the data and push it (Pages serves docs/).

    python -m scraper.daily               # what launchd runs
    python -m scraper.daily --no-push     # everything except the push, for testing
    python -m scraper.daily --sync-only   # only fetch + merge origin/main (add --no-push to keep it local)

Syncing merges origin/main instead of rebasing, so local commits are never rewritten and no one's
uncommitted work is stashed. When both sides changed the data files, they are merged by content
(see merge_data), not by lines. Conflicts in any other file stop the run with a notification.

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

from scraper import details, llm, run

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


def _version(spec: str) -> dict:
    """A data file at a git revision or merge stage (':2:path' ours, ':3:path' theirs)."""
    r = git("show", spec)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else {}


def merge_data(mine: dict, theirs: dict) -> dict:
    """Content merge of the three data files ({name: parsed JSON} per side).
    jobs.json: the job list, `updated` and `sources` of the side scraped last (no union: postings
    that closed since stay gone). details.json / zh.json: union; where both sides have an entry the
    other side's wins (e.g. a 「处理新岗位」 pass), except that fields only a newer VERSION reads
    (grade/location/deadline/languages) are kept. Both caches are then limited to live postings and titles,
    and the jobs' Chinese fields are rebuilt from them."""
    jm, jt = mine.get("jobs.json") or {}, theirs.get("jobs.json") or {}
    jobs = jm if jm.get("updated", "") >= jt.get("updated", "") else jt

    dm, dt = mine.get("details.json") or {}, theirs.get("details.json") or {}
    det = dict(dm)
    for k, t in dt.items():
        m = dm.get(k)
        if not m or "summary" not in m:
            det[k] = t
        elif "summary" in t:
            e = dict(t)
            if m.get("v", 1) > t.get("v", 1):
                e.update({f: m.get(f, "") for f in details.READ}, v=m["v"])
            det[k] = e
    zh = dict(mine.get("zh.json") or {})
    zh.update({k: v for k, v in (theirs.get("zh.json") or {}).items() if v})

    live = {j["id"] for j in jobs.get("jobs", [])}
    titles = {j["title"] for j in jobs.get("jobs", [])}
    det = {k: v for k, v in sorted(det.items()) if k in live}
    zh = {k: v for k, v in sorted(zh.items()) if k in titles}
    for j in jobs.get("jobs", []):
        j["title_zh"] = zh.get(j["title"], "")
        details.merge(j, det.get(j["id"], {}))
    return {"jobs.json": jobs, "details.json": det, "zh.json": zh}


def write_data(data: dict) -> None:
    run.DATA.write_text(json.dumps(data["jobs.json"], ensure_ascii=False, indent=1))
    details.CACHE.write_text(json.dumps(data["details.json"], ensure_ascii=False, indent=0))
    (run.DATA.parent / "zh.json").write_text(json.dumps(data["zh.json"], ensure_ascii=False, indent=0))


def sync() -> int:
    """Fetch and merge origin/main; returns how many upstream commits came in."""
    must("fetch", "--quiet")
    behind = int(must("rev-list", "--count", "HEAD..@{u}"))
    if not behind:
        return 0
    r = git("merge", "--no-edit", "@{u}")
    if r.returncode == 0:
        return behind
    conflicted = set(must("diff", "--name-only", "--diff-filter=U").split())
    if not conflicted or not conflicted <= set(FILES):
        git("merge", "--abort")
        raise RuntimeError(f"merge with origin/main failed: {sorted(conflicted) or r.stderr.strip()[:200]}")
    mine, theirs = {}, {}
    for path in FILES:
        name = Path(path).name
        if path in conflicted:
            mine[name], theirs[name] = _version(f":2:{path}"), _version(f":3:{path}")
        else:
            mine[name] = theirs[name] = json.loads((REPO / path).read_text())
    write_data(merge_data(mine, theirs))
    must("add", *FILES)
    must("commit", "--no-edit")
    print(f"merged {behind} upstream commit(s); data conflicts resolved by content")
    return behind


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
        sync()
        if "--sync-only" in argv:
            if push:
                must("push")
                print("pushed")
            return
        old = json.loads(run.DATA.read_text()) if run.DATA.exists() else {}
        total = llm.TOKEN_BUDGET
        llm.TOKEN_BUDGET = int(total * llm.MAIN_SHARE)  # 国际组织's share; the AI tab gets the rest
        run.main([])
        new = json.loads(run.DATA.read_text())
        print(f"claude: {llm.spent():,} tokens this run (budget {llm.TOKEN_BUDGET:,})"
              + (f"; stopped: {llm.stopped()}" if llm.stopped() else ""))
        llm.TOKEN_BUDGET = total  # the AI tab (aijobs.daily) gets what is left of the whole budget
        alert(problems(old, new))

        must("add", *FILES)
        if git("diff", "--cached", "--quiet", "--", *FILES).returncode == 0:
            print("no data changes")
        else:
            must("commit", "-m", f"Update jobs {new['updated'][:16]}Z", "--", *FILES)

        try:  # the AI tab (aijobs/, docs/ai/): commits its own data files; must never break this run
            from aijobs import daily as ai_daily
            ai_daily.update()
        except Exception as e:
            traceback.print_exc()
            notify(f"AI 岗位更新出错：{type(e).__name__}: {e}"[:200])

        if not push:
            print("not pushed (--no-push)")
            return
        if must("rev-list", "--count", "@{u}..HEAD") == "0":
            print("nothing to push")
            return
        if git("push").returncode:  # the remote moved on during the run: merge once and retry
            sync()
            must("push")
        print("pushed")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:
        traceback.print_exc()
        notify(f"运行出错：{type(e).__name__}: {e}"[:200])
        sys.exit(1)
