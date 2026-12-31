"""Arnold Ventures - own server-rendered careers page, arnoldventures.org/careers.

Each opening is an a.career-list__link (title, location, and "Posted: MM.DD.YYYY" or
"Deadline: MM.DD.YYYY") to /careers/<slug>, whose page is the description (describe). Applications
go to Paylocity (recruiting.paylocity.com), which isn't read. Raises when the list's markup is gone;
an empty list (page says nothing is open) returns []."""
import re

from scraper.boards import roles
from scraper.common import get, iso_date, job, page_describe as describe, soup, text  # noqa: F401

ORG = "Arnold Ventures"
PAGE = "https://www.arnoldventures.org/careers"


def _us_date(s):
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", s)
    return iso_date("%s-%02d-%02d" % (m.group(3), int(m.group(1)), int(m.group(2)))) if m else ""


def fetch():
    s = soup(get(PAGE).text)
    if not s.select_one("h1, h2") or "Careers" not in (s.title.string if s.title else ""):
        raise RuntimeError("Arnold Ventures careers page layout changed")
    out = []
    for a in s.select("a.career-list__link"):
        title = text(a.select_one(".career-list__title"))
        if not title:
            raise RuntimeError("Arnold Ventures careers list layout changed")
        when = text(a.select_one(".career-list__post-date"))
        d = _us_date(when)
        out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], title, a["href"],
                       location=text(a.select_one(".career-list__location")),
                       posted=d if when.lower().startswith("posted") else "",
                       deadline=d if when.lower().startswith("deadline") else ""))
    return roles(ORG, out)
