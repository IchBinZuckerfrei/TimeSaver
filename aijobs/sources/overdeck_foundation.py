"""Overdeck Family Foundation - own WordPress careers page, overdeck.org/about/careers/ (#open-roles).

Each opening is .open-roles .item with an h3 link to /about/careers/<slug>/; the posting page has the
location under its h1 (.page-subheadline) and the description, both read here (a handful of
postings). The standing "General Application: Join Our Community" item is dropped (boards.roles).
No dates are stated. Raises if the open-roles section is gone."""
from scraper.boards import roles
from scraper.common import get, html_text, job, pmap, soup, text

ORG = "Overdeck Family Foundation"
PAGE = "https://overdeck.org/about/careers/"


def _detail(url):
    try:
        page = get(url).text
    except Exception:
        return "", ""  # the list entry alone still makes a posting
    s = soup(page)
    return text(s.select_one(".page-subheadline")), html_text(page)


def fetch():
    s = soup(get(PAGE).text)
    sec = s.select_one("section#open-roles")
    if sec is None:
        raise RuntimeError("Overdeck careers page: #open-roles section is gone")
    items = [(a["href"], text(a)) for a in sec.select(".item h3 a[href]")]
    out = []
    for (url, title), (loc, body) in zip(items, pmap(lambda i: _detail(i[0]), items, 4)):
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], title, url, location=loc,
                       description=body))
    return roles(ORG, out)
