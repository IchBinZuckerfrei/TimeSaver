"""Annenberg Institute for School Reform (Brown) - its own opportunities page
(annenberg.brown.edu/about/opportunities): a list of postdoctoral research associate posts, each with its own
page (the description; applications go through Interfolio, "positions remain open until filled", so no
closing date). Staff positions are on Brown's Workday (brown.wd5.myworkdayjobs.com/staff-careers-brown),
which answers scripts with a Cloudflare challenge, so they are not read. The list raises if the page's
list markup is gone. (Postdoc titles are dropped later by the tab's rules.)"""
from scraper.boards import roles
from scraper.common import get, job, page_describe as describe, soup, text  # noqa: F401

ORG = "Annenberg Institute"
BASE = "https://annenberg.brown.edu"


def fetch():
    s = soup(get(BASE + "/about/opportunities").text)
    rows = s.select(".opportunities_listings li")
    if not rows:
        raise RuntimeError("Annenberg opportunities page layout changed")
    out = []
    for li in rows:
        a = li.select_one(".views-field-title a")
        if not a:
            continue
        out.append(job(ORG, a["href"].rsplit("/", 1)[-1], text(a), BASE + a["href"],
                       location="Providence, RI", unit=text(li.select_one(".views-field-field-initiative-reference"))))
    return roles(ORG, out)
