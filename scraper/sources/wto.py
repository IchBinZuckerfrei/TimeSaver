"""WTO Secretariat -- Workday (wto.wd103.myworkdayjobs.com, site 'External').

Uses the public Workday CXS JSON API. The list response carries the deadline in
a 'dd-mm-yyyy' bullet (which common.workday() does not parse), so this module
calls the API itself and also reads each posting's detail record for the
posting date and the WTO grade ("Grade 7" etc.).
"""
import re

from scraper.common import TIMEOUT, WORKDAY_LOCK, Challenged, _hhmm, iso_date, job, local_instant, session
from scraper.common import workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "WTO"
HOST = "wto.wd103.myworkdayjobs.com"
TENANT, SITE = "wto", "External"
API = f"https://{HOST}/wday/cxs/{TENANT}/{SITE}"
LOCATIONS = {"CWR": "Geneva, Switzerland"}  # Centre William Rappard (HQ)
# "Closing based on Geneva, Switzerland (Time Zone)"; tzdb has no "Europe/Geneva"
CLOSING_TZ = {"Geneva": "Europe/Zurich"}


def _text(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html or "").split())


def _grade(title, desc):
    m = re.search(r"Grade:\s*(Grade\s*\w+|[A-Z]{1,2}-?\d+)", desc)
    if m:
        return m.group(1)
    t = title.lower()
    if "intern" in t:
        return "Intern"
    if "consult" in t:
        return "Consultant"
    return ""


def fetch():
    with WORKDAY_LOCK:
        return _fetch()


def _fetch():
    postings, offset, total = [], 0, None
    while total is None or offset < total:
        r = session.post(API + "/jobs", json={"limit": 20, "offset": offset,
                                              "searchText": "", "appliedFacets": {}},
                         timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        if total is None:
            total = data.get("total", 0)
        page = data.get("jobPostings") or []
        if not page:
            break
        postings += page
        offset += len(page)

    out = []
    for p in postings:
        path = p.get("externalPath", "")
        bullets = p.get("bulletFields") or []
        req_id = bullets[0] if bullets else path.rsplit("_", 1)[-1]
        deadline = deadline_at = ""
        for b in bullets:
            # 'The last day to apply to this job is 31-12-2026-11:59 p.m.- Closing based on
            #  Geneva, Switzerland (Time Zone)'
            m = re.search(r"(\d{1,2})-(\d{1,2})-(\d{4})", b)
            if m and "apply" in b.lower():
                deadline = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
                tz = next((z for k, z in CLOSING_TZ.items() if k in b), "")
                hhmm = _hhmm(b[m.end():])
                if tz and hhmm:
                    deadline_at = local_instant(deadline, hhmm, tz)
        info = {}
        try:
            d = session.get(API + path, timeout=TIMEOUT)
            d.raise_for_status()
            info = d.json().get("jobPostingInfo") or {}
        except Challenged:  # bot challenge: fail the source, it keeps its last postings
            raise
        except Exception:
            pass
        desc = _text(info.get("jobDescription"))
        if not deadline:
            m = re.search(r"Application Deadline:\s*(\d{2})-(\d{2})-(\d{4})", desc)
            if m:
                deadline = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        loc = p.get("locationsText") or info.get("location") or ""
        div = re.search(r"position of .{3,120}? in the ([A-Z][^.]{3,100}?"
                        r"(?:Division|Section|Secretariat|Office|Unit))\b", desc)
        title = p.get("title", "")
        out.append(job(
            ORG, req_id, title, f"https://{HOST}/en-US/{SITE}{path}",
            location=LOCATIONS.get(loc, loc), grade=_grade(title, desc),
            unit=div.group(1) if div else "",
            posted=iso_date(info.get("startDate", "")), deadline=deadline,
            deadline_at=deadline_at))
    return out
