"""WHO - Oracle Taleo career section "ex" on careers.who.int.

List: Taleo's JSON job board endpoint (POST /careersection/rest/jobboard/searchjobs),
which gives title, location and posting date. Grade, deadline and organizational unit
are only on the job detail page, read from its "initialHistory" field (a '!|!'-separated
list of the page's field values, in a fixed order for this career section).

Closing time: the detail page's date-times are rendered in a zone that varies between
requests (its hidden "tz" input always says "CET"). The posting time appears both on
the detail page and in the list, which is requested in UTC (header tz=GMT+00:00); their
difference gives the page's real offset, so the closing date-time becomes an exact
instant (deadline_at, shown in Geneva time = tz "Europe/Zurich"; deadline = its
Geneva calendar date).

IARC posts on this career section too; its postings are left out here and reported by
iarc.py from the same (shared, once-per-run) crawl.
"""
import json
import re
import threading
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote
from zoneinfo import ZoneInfo

from scraper.common import TIMEOUT, duration_zh, job, local_date, session

ORG = "WHO"
HOST = "careers.who.int"
SECTION = "ex"
PORTAL = "101430233"
STANDING = {"1700001"}  # standing "General Profile" talent-pool entry: kept, marked (the user's rule)


# ---- generic Taleo helpers (kept local so this module is self-contained) ----

_MONTHS = {"janv": 1, "fevr": 2, "mars": 3, "avr": 4, "mai": 5, "juin": 6, "juil": 7,
           "aout": 8, "sept": 9, "ene": 1, "abr": 4, "ago": 8, "dic": 12, "set": 9}
_MONTHS3 = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def _month(name):
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().strip(". ")
    return _MONTHS.get(n) or _MONTHS3.get(n[:3]) or 0


def taleo_date(text):
    """'30/Dec/2026, 10:59 PM', '28/dic/2026', 'Dec 2, 2026, 8:58 PM', '2026-12-11' -> ISO."""
    text = (text or "").strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        return m.group(0)
    m = re.match(r"(\d{1,2})[/ ]([^/\s\d,]+)[/ ](\d{4})", text)
    if m and _month(m.group(2)):
        return "%s-%02d-%02d" % (m.group(3), _month(m.group(2)), int(m.group(1)))
    m = re.match(r"([^\s\d,]+)\s+(\d{1,2}),\s*(\d{4})", text)
    if m and _month(m.group(1)):
        return "%s-%02d-%02d" % (m.group(3), _month(m.group(1)), int(m.group(2)))
    return ""


def _search(base, portal, lang, page):
    r = session.post(
        f"{base}/rest/jobboard/searchjobs", params={"lang": lang, "portal": portal},
        headers={"Content-Type": "application/json", "tz": "GMT+00:00", "tzname": "UTC"},
        json={"multilineEnabled": False,
              "sortingSelection": {"sortBySelectionParam": "3", "ascendingSortingOrder": "false"},
              "fieldData": {"fields": {"KEYWORD": "", "LOCATION": ""}, "valid": True},
              "filterSelectionParam": {"searchFilterSelections": []},
              "advancedSearchFiltersSelectionParam": {"searchFilterSelections": []},
              "pageNo": page},
        timeout=TIMEOUT)
    r.raise_for_status()
    data = r.json()
    if data.get("careerSectionUnAvailable"):
        raise RuntimeError("Taleo career section unavailable")
    return data


def taleo_list(host, section, portal, max_pages=100):
    """All requisitions of a Taleo career section, as (lang, requisition) pairs.

    A search only returns postings available in its language, so sweep English
    plus every other language the career section offers."""
    base = f"https://{host}/careersection"
    session.get(f"{base}/{section}/jobsearch.ftl", params={"lang": "en"}, timeout=TIMEOUT)
    out, seen, langs, i = [], set(), ["en"], 0
    while i < len(langs):
        lang = langs[i]
        i += 1
        page, total, got = 1, None, 0
        while page <= max_pages:
            data = _search(base, portal, lang, page)
            if lang == "en" and page == 1:
                langs += [l["code"] for l in data.get("supportedLanguages") or []
                          if l.get("code") and l["code"] not in langs]
            if total is None:
                total = int((data.get("pagingData") or {}).get("totalCount") or 0)
            reqs = data.get("requisitionList") or []
            if not reqs:
                break
            got += len(reqs)
            for q in reqs:
                if q.get("contestNo") and q["contestNo"] not in seen:
                    seen.add(q["contestNo"])
                    out.append((lang, q))
            page_size = int((data.get("pagingData") or {}).get("pageSize") or 25)
            # Taleo counts some postings it then hides, so a page can come back short.
            if got >= total or page * page_size >= total:
                break
            page += 1
    return out


def taleo_detail(host, section, contest_no, lang):
    """Detail-page field values (unescaped) and the index of the job number in them."""
    r = session.get(f"https://{host}/careersection/{section}/jobdetail.ftl",
                    params={"job": contest_no, "lang": lang}, timeout=TIMEOUT)
    r.raise_for_status()
    m = re.search(r'id="initialHistory" value="([^"]*)"', r.text)
    if not m:
        return [], -1
    toks = [re.sub(r"\\(.)", r"\1", unquote(t)).strip() for t in m.group(1).split("!|!")]
    return toks, (toks.index(contest_no) if contest_no in toks else -1)


def taleo_datetime(text):
    """'Jan 5, 2027, 11:59:00 PM' -> naive datetime (None if there is no time)."""
    day = taleo_date(text)
    m = re.search(r"(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp])\.?\s*[Mm]", text or "")
    if not day or not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(4).lower() == "p" else 0)
    return datetime.strptime(day, "%Y-%m-%d").replace(hour=h, minute=int(m.group(2)),
                                                      second=int(m.group(3) or 0))


def taleo_instant(text, posted_utc, posted_local, tz="Europe/Zurich"):
    """Exact closing instant (ISO, expressed in `tz`) from a detail-page date-time.

    The detail page claims one zone (hidden input tz="CET") but the server actually renders
    in a zone that varies from request to request (seen: UTC+1, +2, +3). The page's own
    posting time (posted_local) is shown in that same zone, and the list returns it in UTC
    (posted_utc), so their difference is the rendering offset of this page."""
    dt, pu, pl = taleo_datetime(text), taleo_datetime(posted_utc), taleo_datetime(posted_local)
    if dt is None or pu is None or pl is None:
        return ""
    quarter = 15 * 60
    off = round((pl - pu).total_seconds() / quarter) * quarter
    if abs((pl - pu).total_seconds() - off) > 90 or abs(off) > 14 * 3600:
        return ""
    utc = (dt - timedelta(seconds=off)).replace(tzinfo=timezone.utc)
    return utc.astimezone(ZoneInfo(tz)).isoformat(timespec="seconds")


def taleo_location(raw):
    try:
        vals = json.loads(raw or "")
        if isinstance(vals, list):
            return "; ".join(vals)
    except ValueError:
        pass
    return (raw or "").strip("[]\"")


# ---- WHO specifics ----

def _details(args):
    lang, no, posted_utc = args
    try:
        t, i = taleo_detail(HOST, SECTION, no, lang)
    except Exception:
        return {}
    if i < 0 or len(t) < i + 17:
        return {}
    # after the job number: grade x2, contract type x2, duration x2, posted x2,
    # deadline x2, location x2, (blank) x2, org unit x2, schedule x2
    grade, contract = t[i + 1], t[i + 3]
    if not grade or grade.lower() == "no grade":
        low = contract.lower()
        grade = ("Consultant" if "consult" in low else "Intern" if "intern" in low
                 else contract)
    unit = re.sub(r"^[A-Z]{2}_[A-Z0-9]+\s+", "", t[i + 15])  # 'AF_UGA Uganda' -> 'Uganda'
    at = taleo_instant(t[i + 9], posted_utc, t[i + 7])
    # without a verified instant the rendered date may be off by a day near midnight
    # the description sections are the tokens marked '!*!' (HTML)
    desc = "\n".join(x[3:] for x in t[i:] if x.startswith("!*!"))
    return {"grade": grade, "deadline": local_date(at, "Europe/Zurich") or taleo_date(t[i + 9]),
            "unit": unit, "deadline_at": at, "description": desc,
            "duration": duration_zh(t[i + 5])}  # e.g. "12 MONTHS"


def _crawl():
    reqs = list(taleo_list(HOST, SECTION, PORTAL))
    with ThreadPoolExecutor(max_workers=4) as pool:
        details = list(pool.map(_details, [
            (lang, q["contestNo"], ((q.get("column") or []) + ["", "", ""])[2])
            for lang, q in reqs]))
    out = []
    for (lang, q), d in zip(reqs, details):
        col = q.get("column") or []
        no = q["contestNo"]
        url = f"https://{HOST}/careersection/{SECTION}/jobdetail.ftl?job={no}&lang={lang}"
        out.append(dict(id=no, title=col[0] if col else "", url=url,
                        location=taleo_location(col[1] if len(col) > 1 else ""),
                        # list column 3 is the posting date (rendered in UTC)
                        posted=taleo_date(col[2] if len(col) > 2 else ""),
                        grade=d.get("grade", ""), unit=d.get("unit", ""),
                        deadline=d.get("deadline", ""), deadline_at=d.get("deadline_at", ""),
                        description=d.get("description", ""), duration=d.get("duration", "")))
    return out


_lock = threading.Lock()
_cache = {}


def postings():
    """Every posting of the career section as job() keyword dicts. Crawled once per run and
    shared with scraper/sources/iarc.py (a failed crawl is not cached, so a retry re-crawls)."""
    with _lock:
        if "list" not in _cache:
            _cache["list"] = _crawl()
        return _cache["list"]


def is_iarc(p):
    """IARC (Lyon) posts on this career section too. Its units carry no WHO office code
    ("Evidence Synthesis and Classification"), while WHO's own Lyon posts are HQ units
    ("HQ/HRT ...", "HQ/ACD WHO Academy ...")."""
    if "lyon" not in p["location"].lower():
        return False
    if p["unit"]:
        return not p["unit"].startswith("HQ/")
    return "IARC" in p["description"]


def jobs(org, iarc):
    out = []
    for p in postings():
        if is_iarc(p) == iarc:
            out.append(job(org, **p))
            if p["id"] in STANDING:
                out[-1]["standing"] = True  # run.standing_deadline
    return out


def fetch():
    return jobs(ORG, iarc=False)
