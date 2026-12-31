"""Niskanen Center - WordPress careers page niskanencenter.org/careers/. "Current Openings" is a list of
div.block-current-openings__item (title, department, location, schedule, link to /jobs/<slug>/).
The posting page lists department, location, schedule, experience, salary and the description;
it is fetched by describe(). No dates. An empty list returns []; a missing block raises."""
from scraper.boards import roles
from scraper.common import get, job, page_describe, soup, text

ORG = "Niskanen Center"
PAGE = "https://www.niskanencenter.org/careers/"
describe = page_describe


def fetch():
    s = soup(get(PAGE).text)
    if not s.select_one(".block-current-openings") and "Current Openings" not in s.get_text():
        raise RuntimeError("Niskanen careers page layout changed")
    out = []
    for it in s.select(".block-current-openings__item"):
        a = it.select_one("a[href]")
        loc = " · ".join(x for x in (text(it.select_one(".block-current-openings__item-location")),
                                      text(it.select_one(".block-current-openings__item-schedule"))) if x)
        out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1],
                       text(it.select_one(".block-current-openings__item-title")), a["href"],
                       location=loc, unit=text(it.select_one(".block-current-openings__item-department"))))
    return roles(ORG, out)
