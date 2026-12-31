"""International Solar Alliance (ISA) - the site's own careers API.

isa.int/career is an Angular app whose JS bundle reads https://isa.int/api/v1/careers
(paged JSON: title, slug, department, employment type, experience level, countries/address,
publishAt, expiresAt, status). Postings are shown at isa.int/career/<slug>. expiresAt is a
date stored as midnight UTC, so only the date is used. The API has no description text: the
job description is a PDF (jdPdf, served from doc.isa.int), which describe() reads.
The experience level (experienceLevel: name, minYears) is deliberately not used: experience
requirements must come from the posting text.
Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board.
"""
from scraper.boards import roles
from scraper.common import TIMEOUT, iso_date, job, pdf_text, session

ORG = "ISA"
API = "https://isa.int/api/v1/careers"
_pdfs = {}  # posting url -> job description PDF, filled by fetch()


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
        url = "https://isa.int/career/%s" % (c.get("slug") or c["id"])
        if c.get("jdPdf"):
            _pdfs[url] = "https://doc.isa.int/" + c["jdPdf"].lstrip("/")
        out.append(job(ORG, c["id"], c.get("title", ""), url,
                       location=loc, grade=_name(c.get("employmentType")),
                       unit=_name(c.get("department")),
                       posted=iso_date(c.get("publishAt") or c.get("createdAt") or ""),
                       deadline=iso_date(c.get("expiresAt") or "")))
    return roles(ORG, out)


def describe(job):
    """The job description PDF (the posting page is an app shell with no text)."""
    pdf = _pdfs.get(job["url"])
    return pdf_text(pdf) if pdf else ""
