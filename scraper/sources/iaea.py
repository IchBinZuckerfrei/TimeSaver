"""IAEA - Oracle Taleo career section "ex" on iaea.taleo.net.

(www.iaea.org/about/employment sits behind a Cloudflare challenge, but the vacancy
list it links to is the public Taleo career section, which is not.)
List: Taleo's JSON job board endpoint (POST /careersection/rest/jobboard/searchjobs),
giving title, location and closing date. Organizational unit, posting date and contract
type (and the full job description) come from the job detail page's "initialHistory" field; the grade is in the title,
e.g. 'Business Analyst (SG)(P3)'.
"""
import json
import re
import unicodedata
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote
from zoneinfo import ZoneInfo

from scraper.common import TIMEOUT, _hhmm, duration_zh, job, local_date, local_instant, session

ORG = "IAEA"
HOST = "iaea.taleo.net"
SECTION = "ex"
TZ = "Europe/Vienna"
PORTAL = "8105100373"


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


def taleo_instant(text):
    """Closing date+time from the job board list (requested in UTC via the tz header),
    e.g. '30/Dec/2026, 10:59:00 PM' -> '2026-12-30T23:59:00+01:00' (expressed in HQ time)."""
    d = taleo_date(text)
    clock = text.split(",", 1)[1] if d and "," in (text or "") else ""
    hhmm = _hhmm(re.sub(r"(\d:\d{2}):\d{2}", r"\1", clock))  # drop seconds before AM/PM
    if not (d and hhmm):
        return ""
    at = datetime.fromisoformat(local_instant(d, hhmm, "UTC"))
    return at.astimezone(ZoneInfo(TZ)).isoformat(timespec="seconds")  # shown in HQ time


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


def taleo_location(raw):
    try:
        vals = json.loads(raw or "")
        if isinstance(vals, list):
            return "; ".join(vals)
    except ValueError:
        pass
    return (raw or "").strip("[]\"")


# ---- IAEA specifics ----

_GRADE = re.compile(r"\((P-?\d|D-?\d|G-?\d|NO-?[A-D]|DDG|ADG|SG)\)\s*$", re.I)


def taleo_description(toks):
    """The detail page's rich-text blocks (description, requirements, ...) as one HTML string;
    in initialHistory they are the values prefixed with '!*!'."""
    return "\n".join(x[3:] for x in toks if x.startswith("!*!"))


def _details(args):
    lang, no = args
    try:
        t, i = taleo_detail(HOST, SECTION, no, lang)
    except Exception:
        return {}
    if i < 0 or len(t) < i + 15:
        return {"description": taleo_description(t)}
    # after the job number: org unit x2, location x2, (blank) x2, posted x2,
    # deadline x2, duration x2, contract type x2, ...
    return {"unit": t[i + 1], "posted": taleo_date(t[i + 7]),
            "deadline": taleo_date(t[i + 9]), "contract": t[i + 13],
            # duration is a number of months, e.g. "24"
            "duration": duration_zh(t[i + 11] + " months" if t[i + 11].isdigit() else t[i + 11]),
            "description": taleo_description(t)}


def _grade(title, contract):
    m = _GRADE.search(title)
    if m:
        return m.group(1).upper()
    low = (title + " " + contract).lower()
    if "consult" in low or "special service agreement" in low:
        return "Consultant"
    if "intern" in low:
        return "Intern"
    return contract


def fetch():
    reqs = taleo_list(HOST, SECTION, PORTAL)
    with ThreadPoolExecutor(max_workers=4) as pool:
        details = list(pool.map(_details, [(lang, q["contestNo"]) for lang, q in reqs]))
    out = []
    for (lang, q), d in zip(reqs, details):
        col = q.get("column") or []
        no = q["contestNo"]
        at = taleo_instant(col[2] if len(col) > 2 else "")
        title = col[0] if col else ""
        out.append(job(ORG, no, title,
                       f"https://{HOST}/careersection/{SECTION}/jobdetail.ftl?job={no}&lang={lang}",
                       location=taleo_location(col[1] if len(col) > 1 else ""),
                       grade=_grade(title, d.get("contract", "")), unit=d.get("unit", ""),
                       posted=d.get("posted", ""),
                       # list column 3 is the closing date+time, rendered in UTC; the
                       # deadline is that instant's calendar day in Vienna (HQ)
                       deadline=(local_date(at, TZ) if at else taleo_date(col[2] if len(col) > 2 else ""))
                       or d.get("deadline", ""),
                       deadline_at=at, description=d.get("description", ""),
                       duration=d.get("duration", "")))
    return out
