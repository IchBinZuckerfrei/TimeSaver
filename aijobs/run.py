"""AI tab: run every source in aijobs/sources/, keep the AI roles that are not software
engineering (aijobs/roles.py), merge into docs/ai/data/jobs.json. Same flow as scraper/run.py.

    python -m aijobs.run                     # all sources
    python -m aijobs.run openai apple        # only these modules (for testing; prints, doesn't save)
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

from aijobs import depth, details, roles, sources, translate
from scraper.common import impossible_deadline
from scraper.run import foreign_posting, min_years, other_language_required, title_language

MAX_YOE = 4  # postings requiring 4+ years of experience go (user's rules: 8 on 2026-12-27, 5 on 2026-12-28, 4 on 2026-12-31)

RETRY_PAUSE = 90  # seconds


# research titles the rule keeps although depth.py read them as technical (audit of 2027-01-01): evaluation, benchmark
# and measurement research, and forward-deployed researchers, who work with customers
GENERAL_RESEARCH = re.compile(r"(?i)\beval(?:s|uations?)?\b|benchmark|measurement|forward[- ]deployed")


def excluded(j: dict) -> str:
    """Why a posting Claude has read is left out ('' = kept), by the user's rules: a PhD (or postdoc)
    required, MAX_YOE+ years required, a nationality other than Chinese required, or a language other
    than English, Chinese and German required or the JD written in one (as on 国际组织), or a research role
    whose core work is technical (depth.py)."""
    if roles.phd_required(j.get("degree", "")):
        return "phd"
    if (min_years(j.get("yoe") or "") or 0) >= MAX_YOE:
        return "years"
    nat = j.get("nationality") or ""
    if nat and not re.search(r"中国|中华人民共和国", nat):
        return "nationality"
    if other_language_required(j.get("lang_req") or "", j.get("location") or "") or foreign_posting(j) \
            or title_language(j.get("title") or ""):
        return "language"
    if j.get("track") == "research" and j.get("depth") == "technical" and not GENERAL_RESEARCH.search(j.get("title") or ""):
        return "technical"  # algorithm / model-training / lab research (depth.py; user's rule of 2026-12-31)
    if roles.named_by_jd(j):
        return "named"  # roles the user named, judged by the JD summary (roles.named_by_jd)
    if unpaid(j):
        return "unpaid"  # user's rule of 2026-12-31: 「去掉private sector所有无薪的岗位」
    if j.get("no_sponsor") and j.get("regions") == ["us"]:
        return "sponsor"  # user's rule of 2026-12-31: based in the US and the JD says no visa sponsorship
    if hourly(j):
        return "hourly"  # user's rule of 2026-12-31: 「private小时薪水的不要」
    if roles.generalist_sales(j):
        return "sales"  # user's rule of 2026-12-31: 「纯纯generalist销售不要，垂直领域的可以」
    return ""


# Hourly pay (user's rule of 2026-12-31): the first pay unit the salary names is per hour ("$18.65–$25.96/小时",
# "17.32 欧元/小时"); an annual figure stated first, with an hourly one after it, stays
HOURLY = re.compile(r"(?i)/\s*小时|每小时|时薪|per hour|/\s*h(?:ou)?r\b|hourly|an hour|stundenlohn|/\s*stunde")
OTHER_UNIT = re.compile(r"(?i)/\s*(?:年|月|周)|年薪|月薪|per (?:year|annum|month)|annual|/\s*yr\b")


def hourly(j: dict) -> bool:
    s = j.get("salary") or ""
    h, o = HOURLY.search(s), OTHER_UNIT.search(s)
    return bool(h and (not o or h.start() < o.start()))


# Unpaid roles (user's rule of 2026-12-31): the title says so ("Unpaid", "(Volunteer)", "Volunteer –
# Mentor"), or details.py found the JD stating no pay and wrote salary "无薪". Paid roles
# that manage volunteers ("Volunteer Coordinator", "Volunteer Engagement Manager") and pro bono counsel stay.
UNPAID_TITLE = re.compile(
    r"(?i)\bunpaid\b|\bnon[\s-]?paid\b|\(\s*volunteer\s*\)|\bvolunteer\s+(?:position|role|opportunit\w*|"
    r"mentor|tutor|ambassador|translator|interpreter|reviewer|advisor|adviser|board\s+member)\b|"
    r"^\s*volunteer(?:ing)?\s*(?:$|[-–—:|,(/])|\bunbezahlt|\behrenamt\w*|无薪|无偿|志愿者(?!管理|协调|招募|项目经理)")
UNPAID_SALARY = re.compile(r"(?i)无薪|无报酬|不带薪|无偿|unpaid|volunteer")


def unpaid(j: dict) -> bool:
    return bool(UNPAID_TITLE.search(j.get("title") or "") or UNPAID_SALARY.search(j.get("salary") or ""))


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


def org_of(name) -> str:
    return importlib.import_module(f"aijobs.sources.{name}").ORG


def main(argv, only=None):
    """argv: module names to test (nothing is written). only: module names to re-run (scraper.retry);
    every other source keeps its postings, status and extras as they are."""
    names = argv or sorted(m.name for m in pkgutil.iter_modules(sources.__path__))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run_source, [n for n in names if not only or n in only]))

    # rate limits (HTTP 429) and flaky WAFs often clear after a short pause
    failed = [i for i, r in enumerate(results) if r[3] is not None]
    if failed and not argv and not only:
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
    if only:  # the sources not re-run stay as they are
        fresh_orgs = {org for _, org, _, _ in results}
        for name in names:
            mod = importlib.import_module(f"aijobs.sources.{name}")
            if name in only or mod.ORG in fresh_orgs:
                continue
            DESCRIBERS[mod.ORG] = getattr(mod, "describe", None)
            if mod.ORG in old["sources"]:
                status[mod.ORG] = old["sources"][mod.ORG]
            jobs += [j for j in old["jobs"] if j["org"] == mod.ORG]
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
            if j.get("description"):  # boards that list the JD: read it each run (roles.NO_SPONSOR)
                j["no_sponsor"] = roles.no_sponsorship(j["description"])
            jobs.append(j)

    jobs.sort(key=lambda j: j["first_seen"], reverse=True)
    # long-closed postings with the board's own deadline are dropped before Claude reads them;
    # those whose deadline comes from the JD (details) after the merge below
    t = datetime.now(timezone.utc)
    for j in jobs:
        impossible_deadline(j)  # a deadline before the posting date: shown as none
    closed = sum(1 for j in jobs if closed_long_ago(j, t))
    jobs = [j for j in jobs if not closed_long_ago(j, t)]
    DATA.parent.mkdir(parents=True, exist_ok=True)
    # a partial run (only=) reads and merges only the postings of the re-run sources that answered
    back = {org for _, org, _, err in results if err is None}
    todo = [j for j in jobs if j["org"] in back] if only else jobs
    zh = translate.update((j["title"] for j in todo), prune=not only)  # a partial run keeps every entry
    extra = details.update(todo, DESCRIBERS, prune=not only)
    for j in todo:
        j["title_zh"] = zh.get(j["title"], "")
        details.merge(j, extra.get(j["id"], {}))
    # research postings: technical or general, from title and summary (depth.py; user's rule of 2026-12-31)
    kinds = depth.update(todo, prune=not only)
    for j in jobs:
        if kinds.get(j["id"]):
            j["depth"] = kinds[j["id"]]
    # postings whose JD requires a PhD are left out (the caches above keep them, so they are not read
    # again); a posting not read yet stays until its degree requirement is known
    closed += sum(1 for j in jobs if closed_long_ago(j, t))
    jobs = [j for j in jobs if not closed_long_ago(j, t)]
    # nor those the user's rules leave out by what the JD says (excluded())
    why = {j["id"]: excluded(j) for j in jobs}
    phd = [j for j in jobs if why[j["id"]] == "phd"]
    out = {r: sum(1 for v in why.values() if v == r) for r in ("phd", "years", "nationality", "language", "technical", "unpaid", "named", "sponsor", "hourly", "sales")}
    jobs = [j for j in jobs if not why[j["id"]]]
    for org, s in status.items():
        if not only or org in back:  # the others keep their counts
            s["phd"] = sum(1 for j in phd if j["org"] == org)
    updated = old.get("updated", now) if only else now  # the time of the last full run
    DATA.write_text(json.dumps({"updated": updated, "sources": status, "jobs": jobs},
                               ensure_ascii=False, indent=1))
    print(f"{len(jobs)} jobs (left out by the JD: {out}, "
          f"{closed} closed more than "
          f"{CLOSED_KEEP.days} days ago removed); "
          f"failing: {[o for o, s in status.items() if not s['ok']]}")


if __name__ == "__main__":
    main(sys.argv[1:])
