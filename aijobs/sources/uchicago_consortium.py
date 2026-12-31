"""UChicago Consortium on School Research - its career-opportunities page
(consortium.uchicago.edu/about/career-opportunities): a "Job Postings" table (title linking to a page on the
Consortium's site, publication date) plus a link to the University's Workday (uchicago.wd5.myworkdayjobs.com,
which answers scripts with a Cloudflare challenge, so it is not read). Posting pages carry the description.
Raises if the table's layout is gone; no closing date is stated."""
from scraper.boards import roles
from scraper.common import get, html_text, iso_date, job, page_describe as describe, soup, text  # noqa: F401

ORG = "UChicago Consortium"
BASE = "https://consortium.uchicago.edu"


def fetch():
    s = soup(get(BASE + "/about/career-opportunities").text)
    if s.select_one("table.cols-2") is None and "Job Postings" not in s.get_text():
        raise RuntimeError("Consortium career page layout changed")
    out = []
    for tr in s.select("table tbody tr"):
        a = tr.select_one("td a")
        if not a:
            continue
        url = a["href"] if a["href"].startswith("http") else BASE + a["href"]
        t = tr.select_one("time")
        out.append(job(ORG, a["href"].rsplit("/", 1)[-1], text(a), url, location="Chicago, IL",
                       posted=iso_date(text(t)) if t else "",
                       description=html_text(str(soup(get(url).text).select_one("main, article") or ""))))
    return roles(ORG, out)
