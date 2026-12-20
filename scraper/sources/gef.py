"""Global Environment Facility (GEF) Secretariat - thegef.org/careers.

The "Staff and Consultant Openings" table lists what the GEF advertises itself (mostly
consultancies): Job Title (linked to a terms-of-reference PDF), Location, Closing Date
("January 15, 2027", no time). Staff vacancies are also posted on the World Bank job portal,
which is not scraped. Descriptions are PDFs only, so describe() returns nothing."""
import re

from scraper.common import get, iso_date, job, pdf_text, soup, text

ORG = "GEF"
BASE = "https://www.thegef.org"
PAGE = BASE + "/careers"


def fetch():
    s = soup(get(PAGE).text)
    out = []
    for table in s.select("table"):
        heads = [text(th).lower() for th in table.select("tr th")]
        if not any("title" in h for h in heads):
            continue
        col = {k: next((i for i, h in enumerate(heads) if k in h), None)
               for k in ("title", "location", "clos")}
        for tr in table.select("tr"):
            tds = tr.find_all("td")
            if not tds or col["title"] is None or col["title"] >= len(tds):
                continue
            title = text(tds[col["title"]])
            if not title:
                continue
            a = tds[col["title"]].select_one("a[href]") or tr.select_one("a[href]")
            href = a["href"] if a else PAGE
            url = href if href.startswith("http") else BASE + href
            slug = re.sub(r"\.pdf$", "", url.rsplit("/", 1)[-1], flags=re.I) if a else ""
            cell = lambda k: text(tds[col[k]]) if col[k] is not None and col[k] < len(tds) else ""
            out.append(job(ORG, slug or re.sub(r"\W+", "-", title.lower()).strip("-"), title, url,
                           location=cell("location"), deadline=iso_date(cell("clos"))))
    return out


def describe(job):
    """The link is the terms of reference, a PDF."""
    return pdf_text(job["url"])
