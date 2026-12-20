"""International Solar Alliance (ISA) - the site's own careers API.

isa.int/career is an Angular app whose JS bundle reads https://isa.int/api/v1/careers
(paged JSON: title, slug, department, employment type, experience level, countries/address,
publishAt, expiresAt, status). Postings are shown at isa.int/career/<slug>. expiresAt is a
date stored as midnight UTC, so only the date is used. The API has no description text: the
job description is a PDF (jdPdf, served from doc.isa.int), so describe() returns nothing.
The experience level (experienceLevel: name, minYears) is deliberately not used: experience
requirements must come from the posting text.
"""
from scraper.common import TIMEOUT, iso_date, job, session

ORG = "ISA"
API = "https://isa.int/api/v1/careers"


def _name(d):
    return ((d or {}).get("name") or "").strip()


def fetch():
    items, page = [], 1
    while True:
        r = session.get(API, params={"page": page, "limit": 100}, timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json().get("data") or {}
        items += data.get("items") or []
        if not (data.get("meta") or {}).get("hasNextPage"):
            break
        page += 1
    out = []
    for c in items:
        if c.get("status") != "open" or c.get("isActive") is False or c.get("deletedAt"):
            continue
        loc = (c.get("address") or "").strip() or ", ".join(_name(x) for x in c.get("countries") or [])
        if c.get("isRemote"):
            loc = (loc + " (remote)").strip()
        out.append(job(ORG, c["id"], c.get("title", ""),
                       "https://isa.int/career/%s" % (c.get("slug") or c["id"]),
                       location=loc, grade=_name(c.get("employmentType")),
                       unit=_name(c.get("department")),
                       posted=iso_date(c.get("publishAt") or c.get("createdAt") or ""),
                       deadline=iso_date(c.get("expiresAt") or "")))
    return out


def describe(job):
    """The job description is only a PDF; don't scrape the app shell instead."""
    return ""
