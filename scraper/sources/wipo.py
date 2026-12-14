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
"""
import html
import re
import time
from urllib.parse import unquote

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, job, session

ORG = "WIPO"
TALEO = "https://wipo.taleo.net/careersection"
SECTIONS = ["wp_2", "wp_internship", "wp_2_fel", "wp_ext_yep"]
SECTION_GRADE = {"wp_internship": "Intern", "wp_2_fel": "Fellow", "wp_ext_yep": "Fellow (YEP)"}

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
                         json=body, headers={"tz": "GMT+01:00", "tzname": "Europe/Zurich"},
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
    """Returns dict(unit, grade, location, posted) parsed from the detail page."""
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
    info = {"unit": parts[i + 1] if i + 1 < len(parts) else ""}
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
            deadline = ""
            for c in cols[1:]:
                if DATE_RE.match(c or ""):
                    deadline = iso_date(c[:11], formats=("%d-%b-%Y",))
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
                posted=info.get("posted", ""), deadline=deadline))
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
            out.append(job(
                ORG, f"UNGM-{nid}",
                title_el.get_text(" ", strip=True) if title_el else ref,
                f"{UNGM}/Public/Notice/{nid}",
                location=loc, grade="Consultant",
                posted=iso_date(pub[:11], formats=("%d-%b-%Y",)),
                deadline=iso_date(dl[:11], formats=("%d-%b-%Y",))))
        if len(rows) < 15:
            break
        idx += 1
    return out


def fetch():
    jobs = _taleo_jobs()
    try:
        jobs += _ungm_consultancies()
    except Exception:
        pass  # consultancy feed is secondary; don't lose the staff list over it
    return jobs
