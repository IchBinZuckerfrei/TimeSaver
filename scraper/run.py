"""Run every source, merge into docs/data/jobs.json.

    python -m scraper.run               # all sources
    python -m scraper.run imf undp      # only these modules (for testing; prints, doesn't save)
"""
import importlib
import json
import pkgutil
import re
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aijobs.roles import india_only  # same rule on both tabs (re only, no other imports)
from scraper import details, sources, translate
from scraper.common import get, html_text, job, local_instant

RETRY_PAUSE = 90  # seconds
CLOSED_KEEP = timedelta(days=7)  # closed postings stay this long (the site's 隐藏已截止 hides them), then go
DATA = Path(__file__).resolve().parent.parent / "docs" / "data" / "jobs.json"
# postings found outside the career sites we scrape (e.g. a call for applications on an organization's
# own page), listed by hand: [{"org", "title", "url", optional "deadline", "deadline_at", "location",
# "grade", "unit"}]. They join that org's postings, get the Claude extras and go 7 days after closing.
EXTRA = Path(__file__).resolve().parent / "extra.json"
# postings the user doesn't want listed (by title): drivers, incl. Driver/Clerk and Spanish/French/Portuguese
UNWANTED = re.compile(r"(?i)\bdrivers?\b(?! of\b)|\bchofer|\bmotorista|\bconduct(or|ora|or\(a\)) vehicular|"
                      r"\bchauffeur")
# nor UN DESA internships (UN Careers gives the department as unit; grade "Intern")
DESA = re.compile(r"(?i)\beconomic and social affairs\b|\bDESA\b")
INTERN = re.compile(r"(?i)\bintern(ship)?s?\b")


def wanted(j: dict) -> bool:
    """Not a driver posting, not a UN DESA internship, and not based only in India (the user asked
    for all three)."""
    desa_intern = (DESA.search(j.get("unit") or "")
                   and (INTERN.search(j.get("title") or "") or INTERN.search(j.get("grade") or "")))
    return (not UNWANTED.search(j.get("title") or "") and not desa_intern
            and not india_only(j.get("location") or ""))


def extras() -> list:
    """The hand-listed postings of EXTRA as jobs."""
    out = []
    for e in json.loads(EXTRA.read_text()) if EXTRA.exists() else []:
        j = job(e["org"], e["url"], e["title"], e["url"], location=e.get("location", ""),
                grade=e.get("grade", ""), deadline=e.get("deadline", ""), unit=e.get("unit", ""),
                deadline_at=e.get("deadline_at", ""))
        try:  # the page's text; ASP.NET / SharePoint pages wrap everything in one <form>, kept here
            j["description"] = html_text(re.sub(r"(?i)</?form\b[^>]*>", "", get(j["url"]).text))
        except Exception as err:
            print(f"extra {j['url']}: {err}")
        out.append(j)
    return out


def zone_deadline(j: dict) -> None:
    """A date-only deadline of an org whose module sets DEADLINE_TZ (the user's rule for orgs that
    state no closing time, e.g. UNHCR: Geneva) closes at 23:59 on that day in that zone. Also used
    for a deadline Claude read from the JD. deadline_assumed tells the site the time isn't stated."""
    tz = ZONES.get(j.get("org"))
    if tz and j.get("deadline") and not j.get("deadline_at"):
        j["deadline_at"] = local_instant(j["deadline"], "23:59", tz)
        j["deadline_assumed"] = bool(j["deadline_at"])


def closed_long_ago(j: dict, now: datetime) -> bool:
    """The deadline passed more than CLOSED_KEEP ago (as on the site: a date-only deadline counts as
    open until that day is over everywhere, UTC-12). Such postings are dropped from jobs.json, so the
    data and the details/zh caches don't keep growing; saved.html keeps its own copy of starred and
    marked ones. Same rule as aijobs/run.py."""
    at = j.get("deadline_at") or (j["deadline"] + "T23:59:59-12:00" if j.get("deadline") else "")
    if not at:
        return False
    try:
        t = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError:
        return False
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t + CLOSED_KEEP < now


DESCRIBERS = {}  # org -> the source module's describe(job), if it has one
ZONES = {}      # org -> the source module's DEADLINE_TZ, if it has one (see zone_deadline)
MODS = {}       # module name -> module, or (ORG, error) when it does not import


def load(names):
    """Import every source module up front, so a run uses one snapshot of the code even if files
    change meanwhile; a module that fails to import counts as a failing source."""
    for name in names:
        try:
            MODS[name] = importlib.import_module(f"scraper.sources.{name}")
        except Exception as e:
            traceback.print_exc()
            src = (Path(sources.__path__[0]) / f"{name}.py").read_text()
            m = re.search(r'^ORG = "([^"]+)"', src, re.M)
            MODS[name] = (m.group(1) if m else name, f"import failed: {type(e).__name__}: {e}"[:300])


def run_source(name):
    mod = MODS[name]
    if isinstance(mod, tuple):
        return name, mod[0], [], mod[1]
    DESCRIBERS[mod.ORG] = getattr(mod, "describe", None)
    if getattr(mod, "DEADLINE_TZ", ""):
        ZONES[mod.ORG] = mod.DEADLINE_TZ
    try:
        jobs = mod.fetch()
        return name, mod.ORG, jobs, None
    except Exception as e:  # one broken site must not break the rest
        traceback.print_exc()
        return name, mod.ORG, [], f"{type(e).__name__}: {e}"[:300]


def main(argv):
    names = argv or sorted(m.name for m in pkgutil.iter_modules(sources.__path__))
    load(names)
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
            print(f"== {org} ({name}): {len(jobs)} jobs, error={err}")
            for j in jobs[:5]:
                j = dict(j, description=(j.get("description") or "")[:80])
                print("  ", json.dumps(j, ensure_ascii=False))
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    old = json.loads(DATA.read_text()) if DATA.exists() else {"jobs": [], "sources": {}}
    prev = {j["id"]: j for j in old["jobs"]}
    prev_url = {j["url"]: j for j in old["jobs"]}  # a posting moved to another org keeps its URL

    jobs, status = [], {}
    for name, org, fetched, err in results:
        status[org] = {"ok": err is None, "error": err, "count": len(fetched),
                       "checked": now,
                       "last_ok": now if err is None else old["sources"].get(org, {}).get("last_ok")}
        if err is not None:
            # keep last known postings for a failing source instead of dropping them
            jobs += [j for j in old["jobs"] if j["org"] == org and wanted(j)]
            continue
        seen = set()
        for j in fetched:
            if j["id"] in seen or not wanted(j):
                continue
            seen.add(j["id"])
            seen_before = prev.get(j["id"]) or prev_url.get(j["url"]) or {}
            j["first_seen"] = seen_before.get("first_seen", now)
            jobs.append(j)
    ids = {j["id"] for j in jobs}  # a failing source's kept postings already hold its extras
    for j in extras():
        if j["id"] not in ids and wanted(j):
            j["first_seen"] = prev.get(j["id"], {}).get("first_seen", now)
            jobs.append(j)

    # long closed by the scraped deadline: dropped before Claude sees them, and from the caches too
    t = datetime.now(timezone.utc)
    n = len(jobs)
    for j in jobs:
        zone_deadline(j)
    jobs = [j for j in jobs if not closed_long_ago(j, t)]
    jobs.sort(key=lambda j: j["first_seen"], reverse=True)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    zh = translate.update(j["title"] for j in jobs)
    extra = details.update(jobs, DESCRIBERS)
    for j in jobs:
        j["title_zh"] = zh.get(j["title"], "")
        details.merge(j, extra.get(j["id"], {}))
        zone_deadline(j)
    # closed, or only in India, by what only the JD states: their cache entries stay, so they aren't read again
    jobs = [j for j in jobs if not closed_long_ago(j, t) and wanted(j)]
    print(f"{n - len(jobs)} postings closed more than {CLOSED_KEEP.days} days ago dropped")
    DATA.write_text(json.dumps({"updated": now, "sources": status, "jobs": jobs},
                               ensure_ascii=False, indent=1))
    print(f"{len(jobs)} jobs; failing: {[o for o, s in status.items() if not s['ok']]}")


if __name__ == "__main__":
    main(sys.argv[1:])
