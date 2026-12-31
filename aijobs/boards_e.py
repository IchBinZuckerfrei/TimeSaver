"""Adapters written by agent E (Private Sector sources): BambooHR's public careers JSON."""
from scraper.common import TIMEOUT, html_text, iso_date, job, pmap, session


def _loc(a, b):
    """BambooHR keeps the location twice (free fields and the ATS location); join what is set."""
    parts = [(a or {}).get(k) for k in ("city", "state", "province", "country")] + \
            [(b or {}).get(k) for k in ("city", "state", "province", "country", "addressCountry")]
    seen, out = set(), []
    for p in parts:
        if p and p not in seen:
            seen.add(p)
            out.append(p)
    return ", ".join(out)


def bamboohr(org: str, sub: str) -> list:
    """<sub>.bamboohr.com/careers/list (JSON: id, title, department, employment status, location).
    The posting date and description come from /careers/<id>/detail, one request per posting
    (these boards are small), so no describe() is needed. No closing date."""
    base = "https://%s.bamboohr.com/careers" % sub
    r = session.get(base + "/list", timeout=TIMEOUT)
    r.raise_for_status()
    rows = r.json().get("result") or []

    def detail(row):
        try:
            d = session.get("%s/%s/detail" % (base, row["id"]), timeout=TIMEOUT)
            d.raise_for_status()
            return (d.json().get("result") or {}).get("jobOpening") or {}
        except Exception:
            return {}  # the list row alone still makes a posting

    out = []
    for row, d in zip(rows, pmap(detail, rows, 4)):
        remote = row.get("isRemote") or d.get("locationType") == "1"
        loc = _loc(row.get("location"), row.get("atsLocation"))
        out.append(job(org, str(row["id"]), row.get("jobOpeningName", ""),
                       "%s/%s" % (base, row["id"]), location=loc or ("Remote" if remote else ""),
                       grade=row.get("employmentStatusLabel") or "",
                       unit=row.get("departmentLabel") or "",
                       posted=iso_date(d.get("datePosted") or ""),
                       description=html_text(d.get("description") or "")))
    return out
