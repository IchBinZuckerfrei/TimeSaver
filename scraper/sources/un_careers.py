"""UN Secretariat careers portal (careers.un.org / Inspira).

Includes UNEP, UN-Habitat, UNFCCC, OCHA, peace operations, etc. -- every entity
that recruits through Inspira. Public JSON API behind the careers.un.org SPA.
"""
from datetime import datetime, timedelta

from scraper.common import TIMEOUT, job, session

ORG = "UN Secretariat"

API = "https://careers.un.org/api/public/opening/jo/list/filteredV2/en"
PAGE = 500


def _ny_date(ts):
    """API timestamps are UTC; deadlines are 23:59:59 New York time."""
    if not ts:
        return ""
    try:
        dt = datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return ts[:10]
    return (dt - timedelta(hours=5)).strftime("%Y-%m-%d")


def fetch():
    out, seen, page = [], set(), 0
    while True:
        r = session.post(API, json={
            "filterConfig": {"keyword": ""},
            "pagination": {"page": page, "itemPerPage": PAGE,
                           "sortBy": "startDate", "sortDirection": -1},
        }, timeout=TIMEOUT * 2)
        r.raise_for_status()
        data = r.json()["data"]
        items = data.get("list") or []
        for p in items:
            jid = p.get("jobId")
            if jid in seen:
                continue
            seen.add(jid)
            stations = ", ".join(
                (d.get("description") or "").title() for d in (p.get("dutyStation") or []))
            grade = p.get("jobLevel") or ""
            if grade == "CON":
                grade = "Consultant"
            elif grade == "I-1":
                grade = "Intern"
            out.append(job(
                ORG, str(jid),
                p.get("postingTitle") or p.get("jobTitle") or "",
                f"https://careers.un.org/jobSearchDescription/{jid}?language=en",
                location=stations, grade=grade,
                unit=(p.get("dept") or {}).get("name", ""),
                posted=_ny_date(p.get("startDate")),
                deadline=_ny_date(p.get("endDate"))))
        total = data.get("count") or 0
        page += 1
        if len(items) < PAGE or page * PAGE >= total:
            break
    return out
