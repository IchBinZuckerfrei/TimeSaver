"""WIPO -- Oracle Taleo career sections + individual consultancies on UNGM.

Taleo (wipo.taleo.net) exposes the JSON endpoint its own job-search page calls:
POST /careersection/rest/jobboard/searchjobs?portal=<portalNo>. Career sections:
  wp_2           all staff vacancies (PD, GS and NPO sections are subsets)
  wp_internship  internships
  wp_2_fel       fellowships
  wp_ext_yep     Young Experts Programme
The list has no grade / unit / posting date, so each requisition's detail page
is fetched and its embedded 'initialHistory' field data is read.

WIPO advertises individual consultancies (ICS) on UNGM, which is queried with
the same public search call its notice page makes (agency 64 = WIPO).

Closing time: the Taleo list renders the deadline ('04-Jan-2027, 10:59:00 PM') in the
zone given by the request's tz/tzname headers, so it is requested in UTC and converted;
deadline = the Geneva calendar date. (The detail page's own rendering zone does not
match its "tz" label, so it is not used.) UNGM shows '18-Dec-2026 16:00 (GMT 1.00)'.
"""
import html
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, job, local_date, session

ORG = "WIPO"
TALEO = "https://wipo.taleo.net/careersection"
SECTIONS = ["wp_2", "wp_internship", "wp_2_fel", "wp_ext_yep"]
SECTION_GRADE = {"wp_internship": "Intern", "wp_2_fel": "Fellow", "wp_ext_yep": "Fellow (YEP)"}

TZ = "Europe/Zurich"  # Geneva (tzdb has no "Europe/Geneva")

UNGM = "https://www.ungm.org"
UNGM_AGENCY = "64"

DATE_RE = re.compile(r"^\d{1,2}-[A-Za-z]{3}-\d{4}")
GRADE_RE = re.compile(r"^(P|D|G|NO|NP|ADG|DDG)-?(\d{0,2}|[A-D])$", re.I)


def _taleo_portal(section):
    r = session.get(f"{TALEO}/{section}/jobsearch.ftl?lang=en", timeout=TIMEOUT)
    r.raise_for_status()
    m = re.search(r"portalNo:\s*'(\d+)'", r.text)
    if not m:
        raise RuntimeError(f"no Taleo portal number for {section}")
    return m.group(1)


def _taleo_search(portal):
    out, page = [], 1
    while True:
        body = {
            "multilineEnabled": False,
            "sortingSelection": {"sortBySelectionParam": "3", "ascendingSortingOrder": "false"},
            "fieldData": {"fields": {"KEYWORD": "", "LOCATION": "", "ORGANIZATION": ""}, "valid": True},
            "filterSelectionParam": {"searchFilterSelections": []},
            "advancedSearchFiltersSelectionParam": {"searchFilterSelections": []},
            "pageNo": page,
        }
        r = session.post(f"{TALEO}/rest/jobboard/searchjobs?lang=en&portal={portal}",
                         json=body, headers={"tz": "GMT+00:00", "tzname": "UTC"},
                         timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        reqs = data.get("requisitionList") or []
        out += reqs
        paging = data.get("pagingData") or {}
        total = paging.get("totalCount") or 0
        size = paging.get("pageSize") or 25
        if not reqs or page * size >= total:
            break
        page += 1
    return out


def _taleo_detail(section, job_id, contest_no):
    """Returns dict(unit, grade, location, posted, description) parsed from the detail page."""
    r = session.get(f"{TALEO}/{section}/jobdetail.ftl?job={job_id}&lang=en", timeout=TIMEOUT)
    r.raise_for_status()
    m = re.search(r'id="initialHistory"[^>]*value="([^"]*)"', r.text)
    if not m:
        return {}
    parts = [unquote(p).replace("\\:", ":").strip()
             for p in html.unescape(m.group(1)).split("!|!")]
    try:
        i = parts.index(contest_no)
    except ValueError:
        return {}
    info = {"unit": parts[i + 1] if i + 1 < len(parts) else "",
            # the description sections are the tokens marked '!*!' (HTML)
            "description": "\n".join(p[3:] for p in parts[i:] if p.startswith("!*!"))}
    if i + 2 < len(parts) and GRADE_RE.match(parts[i + 2]):
        g = parts[i + 2].upper()
        mm = re.match(r"^([A-Z]+)-?(\w+)$", g)
        info["grade"] = f"{mm.group(1)}-{mm.group(2)}" if mm else g
    for k in range(i + 1, min(i + 15, len(parts))):
        if DATE_RE.match(parts[k]):
            info["posted"] = iso_date(parts[k][:11], formats=("%d-%b-%Y",))
            loc = parts[k - 1]
            if loc and "<" not in loc:
                info["location"] = loc
            break
    return info


def _utc_deadline(text):
    """'04-Jan-2027, 10:59:00 PM' (rendered in UTC) -> instant in Geneva time; '' if no time."""
    m = re.match(r"(\d{1,2}-[A-Za-z]{3}-\d{4}),\s*(\d{1,2}:\d{2}(?::\d{2})?\s*[AP]M)", text or "")
    if not m:
        return ""
    for fmt in ("%d-%b-%Y %I:%M:%S %p", "%d-%b-%Y %I:%M %p"):
        try:
            dt = datetime.strptime(m.group(1) + " " + m.group(2).upper(), fmt)
        except ValueError:
            continue
        return dt.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(TZ)).isoformat(timespec="seconds")
    return ""


def _ungm_deadline(text):
    """'18-Dec-2026 16:00 (GMT 1.00)' -> '2026-12-18T16:00:00+01:00'; '' if unparseable."""
    m = re.match(r"(\d{1,2}-[A-Za-z]{3}-\d{4})\s+(\d{1,2}):(\d{2})\s*\(GMT\s*([+-]?)(\d{1,2})"
                 r"(?:[.:](\d{2}))?\)", " ".join((text or "").split()))
    if not m:
        return ""
    frac = m.group(6) or "00"
    mins = int(frac) if frac in ("00", "30", "45") else round(int(frac) * 60 / 100)
    off = timedelta(hours=int(m.group(5)), minutes=mins) * (-1 if m.group(4) == "-" else 1)
    try:
        dt = datetime.strptime(m.group(1), "%d-%b-%Y").replace(
            hour=int(m.group(2)), minute=int(m.group(3)), tzinfo=timezone(off))
    except ValueError:
        return ""
    return dt.isoformat(timespec="seconds")


def _fmt_location(loc):
    # 'CH-Geneva' -> 'Geneva, CH'
    m = re.match(r"^([A-Z]{2})-(.+)$", loc or "")
    return f"{m.group(2)}, {m.group(1)}" if m else (loc or "")


def _taleo_jobs():
    out = []
    for section in SECTIONS:
        portal = _taleo_portal(section)
        for req in _taleo_search(portal):
            cols = req.get("column") or []
            title = cols[0] if cols else ""
            deadline = deadline_at = ""
            for c in cols[1:]:
                if DATE_RE.match(c or ""):
                    deadline_at = _utc_deadline(c)
                    # date-only columns (e.g. internship roster) carry no time: keep the date
                    deadline = local_date(deadline_at, TZ) or iso_date(c[:11], formats=("%d-%b-%Y",))
            contest = req.get("contestNo") or req.get("jobId")
            try:
                info = _taleo_detail(section, req["jobId"], contest)
            except Exception:
                info = {}
            time.sleep(0.3)
            grade = info.get("grade") or SECTION_GRADE.get(section) or (cols[1] if len(cols) > 2 else "")
            out.append(job(
                ORG, contest, title,
                f"{TALEO}/{section}/jobdetail.ftl?job={req['jobId']}&lang=en",
                location=_fmt_location(info.get("location", "")),
                grade=grade, unit=info.get("unit", ""),
                posted=info.get("posted", ""), deadline=deadline, deadline_at=deadline_at,
                description=info.get("description", "")))
    return out


def _ungm_consultancies():
    page = session.get(f"{UNGM}/Public/Notice?organization=wipo&type=IndividualConsultant",
                       timeout=TIMEOUT)
    page.raise_for_status()
    m = re.search(r'name="__RequestVerificationToken" type="hidden" value="([^"]+)"', page.text)
    headers = {"RequestVerificationToken": m.group(1)} if m else {}
    out, idx = [], 0
    while idx < 20:
        opts = {"PageIndex": idx, "PageSize": 15, "Title": "", "Description": "", "Reference": "",
                "PublishedFrom": "", "PublishedTo": "", "DeadlineFrom": "", "DeadlineTo": "",
                "Countries": [], "Agencies": [UNGM_AGENCY], "UNSPSCs": [],
                "NoticeTypes": ["IndividualConsultant"], "SortField": "Deadline",
                "SortAscending": True, "isPicker": False, "IsSustainable": False,
                "IsActive": True, "NoticeDisplayType": None,
                "NoticeSearchTotalLabelId": "noticeSearchTotal", "TypeOfCompetitions": []}
        r = session.post(f"{UNGM}/Public/Notice/Search", json=opts, headers=headers, timeout=TIMEOUT)
        r.raise_for_status()
        rows = BeautifulSoup(r.text, "lxml").select("div.tableRow.dataRow")
        if not rows:
            break
        for row in rows:
            nid = row.get("data-noticeid")
            cells = row.select("div.tableCell")
            title_el = row.select_one(".resultTitle .ungm-title")
            texts = [c.get_text(" ", strip=True) for c in cells]
            # cells: [options, title, deadline, published, agency, type, reference, country]
            dl = texts[2] if len(texts) > 2 else ""
            pub = texts[3] if len(texts) > 3 else ""
            ref = texts[6] if len(texts) > 6 else ""
            loc = texts[7] if len(texts) > 7 else ""
            at = _ungm_deadline(dl)
            out.append(job(
                ORG, f"UNGM-{nid}",
                title_el.get_text(" ", strip=True) if title_el else ref,
                f"{UNGM}/Public/Notice/{nid}",
                location=loc, grade="Consultant",
                posted=iso_date(pub[:11], formats=("%d-%b-%Y",)),
                deadline=iso_date(dl[:11], formats=("%d-%b-%Y",)), deadline_at=at))
        if len(rows) < 15:
            break
        idx += 1
    return out


def describe(j):
    """Description for a posting fetched without one: UNGM consultancy notices (server-rendered;
    the summary and description panels, without the long country / UNSPSC lists), or a Taleo
    posting whose detail page failed during fetch()."""
    if j["url"].startswith(UNGM):
        r = session.get(j["url"], timeout=TIMEOUT)
        r.raise_for_status()
        items = BeautifulSoup(r.text, "lxml").select("#noticeDetail .ungm-list-item")
        return "\n".join(str(x) for x in items)
    m = re.match(re.escape(TALEO) + r"/([^/]+)/jobdetail\.ftl\?job=([^&]+)", j["url"])
    if not m:
        return ""
    return _taleo_detail(m.group(1), m.group(2), j["id"].split(":", 1)[1]).get("description", "")


def fetch():
    jobs = _taleo_jobs()
    try:
        jobs += _ungm_consultancies()
    except Exception:
        pass  # consultancy feed is secondary; don't lose the staff list over it
    return jobs
