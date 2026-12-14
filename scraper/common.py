"""Shared helpers for source modules.

Every module in scraper/sources/ exposes:
    ORG  = "IMF"               # display name
    def fetch() -> list[dict]  # list of job() dicts; raise on failure

Keep code Python 3.9 compatible (no match statements, no `X | Y` types).
"""
import re
from datetime import datetime
from typing import Optional

import requests

TIMEOUT = 30
session = requests.Session()
session.headers.update({
    "User-Agent": "job-tracker/1.0 (personal job board aggregator)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
})


def job(org: str, id: str, title: str, url: str,
        location: str = "", grade: str = "", posted: str = "",
        deadline: str = "", unit: str = "") -> dict:
    """posted / deadline: ISO date 'YYYY-MM-DD' when known, else ''."""
    return {
        "id": f"{org}:{id}",
        "org": org,
        "title": " ".join(title.split()),
        "url": url,
        "location": " ".join(location.split()),
        "grade": grade.strip(),
        "unit": unit.strip(),
        "posted": posted,
        "deadline": deadline,
    }


def iso_date(text: str, formats=("%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d", "%d %b %Y",
                                 "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y")) -> str:
    """Best-effort parse of a date string to YYYY-MM-DD; '' if it fails."""
    if not text:
        return ""
    text = text.strip()
    m = re.match(r"\d{4}-\d{2}-\d{2}", text)
    if m:
        return m.group(0)
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


def workday(org: str, host: str, tenant: str, site: str,
            page_size: int = 20, max_jobs: int = 2000) -> list:
    """Public Workday CXS job search, e.g. imf.wd5.myworkdayjobs.com / imf / IMF."""
    api = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
    out, offset, total = [], 0, None
    while total is None or offset < min(total, max_jobs):
        r = session.post(api, json={"limit": page_size, "offset": offset,
                                    "searchText": "", "appliedFacets": {}},
                         timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        if total is None:
            total = data.get("total", 0)
        postings = data.get("jobPostings", [])
        if not postings:
            break
        for p in postings:
            path = p.get("externalPath", "")
            bullets = p.get("bulletFields") or []
            deadline = ""
            for b in bullets:
                m = re.search(r"(\d{1,2}/\d{1,2}/\d{4})", b)
                if m and "apply" in b.lower():
                    deadline = iso_date(m.group(1))
            out.append(job(org, bullets[0] if bullets else path, p.get("title", ""),
                           f"https://{host}/en-US/{site}{path}",
                           location=p.get("locationsText", ""), deadline=deadline))
        offset += len(postings)
    return out
