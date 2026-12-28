"""AI tab: run every source in aijobs/sources/, keep the AI roles that are not software
engineering (aijobs/roles.py), merge into docs/ai/data/jobs.json. Same flow as scraper/run.py.

    python -m aijobs.run                     # all sources
    python -m aijobs.run openai apple        # only these modules (for testing; prints, doesn't save)
"""
import importlib
import json
import pkgutil
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aijobs import details, roles, sources, translate
from scraper.run import MAX_YOE, min_years

RETRY_PAUSE = 90  # seconds
DATA = Path(__file__).resolve().parent.parent / "docs" / "ai" / "data" / "jobs.json"
# Postings closed longer than this are removed from the data (user's rule), so jobs.json and the
# caches don't grow with postings that boards leave up after the deadline; within it, the site
# still hides them (「隐藏已截止」). Marked and starred jobs keep a snapshot in the browser.
CLOSED_KEEP = timedelta(days=7)


def closed_long_ago(j: dict, now: datetime) -> bool:
    """Deadline more than CLOSED_KEEP ago. A date-only deadline lasts until that day ends in
    UTC-12, as on the site (docs/ai/app.js closesAt)."""
    at = j.get("deadline_at") or (j["deadline"] + "T23:59:59-12:00" if j.get("deadline") else "")
    try:
        closes = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError:
        return False
    if closes.tzinfo is None:
        closes = closes.replace(tzinfo=timezone.utc)
    return closes < now - CLOSED_KEEP


DESCRIBERS = {}  # org -> the source module's describe(job), if it has one
FETCHED = {}     # org -> postings on the board before roles.select()


def run_source(name):
    mod = importlib.import_module(f"aijobs.sources.{name}")
    DESCRIBERS[mod.ORG] = getattr(mod, "describe", None)
    try:
        fetched = mod.fetch()
        jobs = roles.select(mod.ORG, fetched)
        FETCHED[mod.ORG] = len(fetched)
        return name, mod.ORG, jobs, None
    except Exception as e:  # one broken site must not break the rest
        traceback.print_exc()
        return name, mod.ORG, [], f"{type(e).__name__}: {e}"[:300]


def main(argv):
    names = argv or sorted(m.name for m in pkgutil.iter_modules(sources.__path__))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run_source, names))

    # rate limits (HTTP 429) and flaky WAFs often clear after a short pause
    failed = [i for i, r in enumerate(results) if r[3] is not None]
    if failed and not argv:
        time.sleep(RETRY_PAUSE)
        for i in failed:
            print(f"retrying {results[i][0]}")
            results[i] = run_source(results[i][0])

    if argv:  # test mode
        for name, org, jobs, err in results:
            print(f"== {org} ({name}): {len(jobs)} AI roles of {FETCHED.get(org, 0)}, error={err}")
            for j in jobs[:5]:
                j = dict(j, description=(j.get("description") or "")[:80])
                print("  ", json.dumps(j, ensure_ascii=False))
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    old = json.loads(DATA.read_text()) if DATA.exists() else {"jobs": [], "sources": {}}
    prev = {j["id"]: j for j in old["jobs"]}

    jobs, status = [], {}
    for name, org, fetched, err in results:
        status[org] = {"ok": err is None, "error": err, "count": len(fetched),
                       "fetched": FETCHED.get(org, 0), "checked": now,
                       "last_ok": now if err is None else old["sources"].get(org, {}).get("last_ok")}
        if err is not None:
            # keep last known postings for a failing source instead of dropping them
            jobs += [j for j in old["jobs"] if j["org"] == org]
            continue
        seen = set()
        for j in fetched:
            if j["id"] in seen:
                continue
            seen.add(j["id"])
            j["first_seen"] = prev.get(j["id"], {}).get("first_seen", now)
            jobs.append(j)

    jobs.sort(key=lambda j: j["first_seen"], reverse=True)
    # long-closed postings with the board's own deadline are dropped before Claude reads them;
    # those whose deadline comes from the JD (details) after the merge below
    t = datetime.now(timezone.utc)
    closed = sum(1 for j in jobs if closed_long_ago(j, t))
    jobs = [j for j in jobs if not closed_long_ago(j, t)]
    DATA.parent.mkdir(parents=True, exist_ok=True)
    zh = translate.update(j["title"] for j in jobs)
    extra = details.update(jobs, DESCRIBERS)
    for j in jobs:
        j["title_zh"] = zh.get(j["title"], "")
        details.merge(j, extra.get(j["id"], {}))
    # postings whose JD requires a PhD are left out (the caches above keep them, so they are not read
    # again); a posting not read yet stays until its degree requirement is known
    closed += sum(1 for j in jobs if closed_long_ago(j, t))
    jobs = [j for j in jobs if not closed_long_ago(j, t)]
    phd = [j for j in jobs if roles.phd_required(j.get("degree", ""))]
    jobs = [j for j in jobs if not roles.phd_required(j.get("degree", ""))]
    # nor those that require 8+ years of experience (user's rule, 2026-12-27; same reading as 国际组织)
    senior = [j for j in jobs if (min_years(j.get("yoe") or "") or 0) >= MAX_YOE]
    jobs = [j for j in jobs if (min_years(j.get("yoe") or "") or 0) < MAX_YOE]
    for org, s in status.items():
        s["phd"] = sum(1 for j in phd if j["org"] == org)
    DATA.write_text(json.dumps({"updated": now, "sources": status, "jobs": jobs},
                               ensure_ascii=False, indent=1))
    print(f"{len(jobs)} jobs ({len(phd)} requiring a PhD and {len(senior)} requiring 8+ years left out, "
          f"{closed} closed more than "
          f"{CLOSED_KEEP.days} days ago removed); "
          f"failing: {[o for o, s in status.items() if not s['ok']]}")


if __name__ == "__main__":
    main(sys.argv[1:])
