"""Russell Sage Foundation - own page, russellsage.org/about/careers.

The page body ("Below you will find current career opportunities") lists each opening as a link to a
PDF job description (e.g. /sites/default/files/2026-10/rsf_programasst_10282026.pdf); the PDF text is
the description (describe, via pdf_text). No dates, locations or application system are stated.
The page body block is required: raises if it is gone; no links returns []."""
from urllib.parse import urljoin

from scraper.boards import roles
from scraper.common import get, job, pdf_text, soup, text

ORG = "Russell Sage Foundation"
PAGE = "https://www.russellsage.org/about/careers"


def describe(j):
    return pdf_text(j["url"])


def fetch():
    s = soup(get(PAGE).text)
    body = next((b for b in s.select(".field--name-body")
                 if "career opportunities" in text(b).lower()), None)
    if body is None:
        raise RuntimeError("Russell Sage careers page layout changed")
    out = []
    for a in body.select("a[href]"):
        url = urljoin(PAGE, a["href"])
        title = text(a)
        if title and url.lower().endswith(".pdf"):
            out.append(job(ORG, url.rsplit("/", 1)[-1], title, url))
    return roles(ORG, out)
