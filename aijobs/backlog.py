"""Read the Private Sector tab's backlog of postings without Claude extras, as fast as the user's
Claude usage allows (the user's wish of 2026-12-28, 「尽快读完」, when ~19,600 big-tech postings were
waiting; the daily run reads aijobs.details.MAX_PER_RUN a day).

    nohup python3 -u -m aijobs.backlog >> ~/Library/Logs/job-tracker/backlog.log 2>&1 &

It fetches every source once (for the descriptions the boards return with their lists), then reads the
waiting postings in chunks of CHUNK (WORKERS Claude calls at a time). Each chunk runs under
scraper.daily.LOCK and ends with the cache saved, the new extras merged into docs/ai/data/jobs.json
(with the PhD and years-of-experience rules applied as in aijobs.run) and a commit and push, so nothing read is
lost if it stops. When Claude reports the usage limit it waits PAUSE and goes on. It starts no chunk
from 3:00 until the 4:00 daily run has the lock (then waits for it), so the two never write the same
files and the daily run is never skipped. Stops when nothing
is left (or after MAX_HOURS).
"""
import fcntl
import json
import pkgutil
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from aijobs import daily as ai_daily, details, roles, run, sources
from scraper import llm
from scraper.daily import LOCK, git, must, sync
from scraper.run import min_years

CHUNK = 1000         # postings per chunk (one commit each)
WORKERS = 8          # Claude calls at a time
PAUSE = 60 * 60      # after the usage limit
MAX_HOURS = 48
FILES = ai_daily.FILES


def fetch_all() -> dict:
    """id -> job (with description) for every source that answers."""
    names = sorted(m.name for m in pkgutil.iter_modules(sources.__path__))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run.run_source, names))
    out = {}
    for _, org, jobs, err in results:
        for j in jobs:
            out.setdefault(j["id"], j)
    failed = [org for _, org, _, err in results if err]
    print(f"backlog: fetched {len(out)} postings; failed: {failed}", flush=True)
    return out


def near_daily(now: datetime) -> bool:
    """3:00-4:05: a chunk started now could still hold the lock at 4:00, and the daily run would skip."""
    return now.hour == 3 or now.hour == 4 and now.minute < 5


def chunk(fresh: dict) -> int:
    """Read one chunk under the lock, merge, commit and push. Returns how many are left."""
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # waits for the daily run / an hourly retry to finish
        sync()
        data = json.loads(run.DATA.read_text())
        cache = details.load()
        waiting = [j for j in data["jobs"] if details.needs(j, cache.get(j["id"], {}))]
        todo = []
        for j in waiting[:CHUNK]:
            f = fresh.get(j["id"])
            todo.append(dict(j, description=f.get("description", "")) if f else dict(j))
        if not todo:
            return 0
        extra = details.update(todo, run.DESCRIBERS, prune=False)
        t = datetime.now(timezone.utc)
        keep, phd, senior = [], {}, 0
        for j in data["jobs"]:
            if j["id"] in extra:
                details.merge(j, extra[j["id"]])
            if roles.phd_required(j.get("degree", "")):
                phd[j["org"]] = phd.get(j["org"], 0) + 1
            elif (min_years(j.get("yoe") or "") or 0) >= run.MAX_YOE:
                senior += 1
            elif not run.closed_long_ago(j, t):
                keep.append(j)
        for org, n in phd.items():
            s = data["sources"].get(org)
            if s is not None:
                s["phd"] = s.get("phd", 0) + n
        data["jobs"] = keep
        run.DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        left = sum(1 for j in keep if details.needs(j, extra.get(j["id"], {})))
        print(f"backlog: {len(keep)} jobs ({sum(phd.values())} requiring a PhD and {senior} requiring "
              f"{run.MAX_YOE}+ years left out); {left} waiting; claude {llm.spent():,} tokens so far", flush=True)
        must("add", *FILES)
        if git("diff", "--cached", "--quiet", "--", *FILES).returncode:
            must("commit", "-m", f"AI backlog: {len(todo)} postings read, {left} waiting", "--", *FILES)
            must("push")
        return left


def main() -> None:
    llm.TOKEN_BUDGET = 10 ** 9  # the usage limit is the cap here
    details.MAX_PER_RUN = CHUNK
    details.WORKERS = WORKERS
    start = time.time()
    print(f"== {datetime.now():%Y-%m-%d %H:%M} AI backlog", flush=True)
    fresh = fetch_all()
    while time.time() - start < MAX_HOURS * 3600:
        now = datetime.now()
        if near_daily(now):
            time.sleep(300)
            continue
        left = chunk(fresh)
        if not left:
            print("backlog: done", flush=True)
            return
        if llm.unavailable():
            print(f"backlog: {llm.unavailable()}; waiting {PAUSE // 60} min", flush=True)
            time.sleep(PAUSE)
            llm._unavailable = ""  # try again
        else:
            time.sleep(30)  # let a waiting retry or daily run take the lock


if __name__ == "__main__":
    main()
