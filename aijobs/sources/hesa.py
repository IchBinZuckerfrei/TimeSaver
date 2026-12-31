"""Higher Education Strategy Associates (HESA, Toronto) - own careers page higheredstrategy.com/careers/.

Elementor page: each opening is li.ha-list-item whose detail has a "Location:" line (a.ha-link to its own page, h4.ha-list-title,
p.ha-list-detail "Full-time, Permanent ... / Location: ..."). The page's boilerplate line says "There
are no employment opportunities at this time" even while an opening is listed (checked 2026-12-31:
Vice-President), so the list itself decides. No dates on the list or the posting page; the posting
page is the description. No openings -> []; a page without the careers heading raises."""
import re

from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "HESA"
PAGE = "https://higheredstrategy.com/careers/"


def fetch():
    s = soup(get(PAGE).text)
    if "careers" not in text(s.select_one("h1, h2, title")).lower():
        raise RuntimeError("HESA careers page layout changed")
    out = []
    for li in s.select("li.ha-list-item"):
        a = li.select_one("a.ha-link")
        t = li.select_one(".ha-list-title")
        if a is None or t is None or "location:" not in text(li).lower():
            continue  # the site's menu and promo tiles use the same list widget
        detail = [x.strip() for x in li.select_one(".ha-list-detail").get_text("\n").split("\n") if x.strip()] \
            if li.select_one(".ha-list-detail") else []
        loc = next((re.sub(r"^Location:\s*", "", x) for x in detail if x.lower().startswith("location:")), "")
        grade = next((x for x in detail if not x.lower().startswith("location:")), "")
        out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], text(t), a["href"],
                       location=loc, grade=grade))
    return roles(ORG, out)


def describe(job):
    s = soup(get(job["url"]).text)
    return html_text(str(s.select_one("main") or s))
