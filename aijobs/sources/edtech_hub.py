"""EdTech Hub - edtechhub.org/jobs/ redirects to /opportunities/, a server-rendered WordPress list
(a.op-listing__inner: h2 title, then paragraphs with the country, a blurb and "Contract, Posted
9 Dec 2026."). It mixes vacancies with calls for proposals / tenders to hire agencies, which are
not jobs and are dropped. Posting pages are the descriptions. No closing date in the list (some
pages state one in prose). An empty list is normal (only a call for proposals at the time of
writing); the page's heading "Opportunities with EdTech Hub" must exist or fetch raises."""
import re

from scraper.boards import roles
from scraper.common import get, iso_date, job, page_describe, soup, text

ORG = "EdTech Hub"
PAGE = "https://edtechhub.org/opportunities/"
NOT_A_JOB = re.compile(r"(?i)\b(call for proposals?|request for (proposals?|quotations?|expressions?)|"
                       r"invitation to (tender|bid)|tender)\b")


def fetch():
    s = soup(get(PAGE).text)
    if not s.find(lambda t: t.name in ("h1", "h2") and "opportunities" in text(t).lower()):
        raise RuntimeError("EdTech Hub: opportunities page layout changed")
    out = []
    for a in s.select("a.op-listing__inner"):
        title = text(a.select_one("h2, h3"))
        if NOT_A_JOB.search(title):
            continue
        ps = [text(p) for p in a.find_all("p")]
        m = re.search(r"Posted\s+(\d{1,2}\s+\w+\s+\d{4})", " ".join(ps))
        kind = ps[-1].split(",")[0] if ps and "Posted" in ps[-1] else ""
        out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], title, a["href"],
                       location=ps[0] if len(ps) > 2 else "", grade=kind,
                       posted=iso_date(m.group(1)) if m else ""))
    return roles(ORG, out)


describe = page_describe
