"""Global Partnership for Education (GPE) - the "Jobs at GPE" table on globalpartnership.org/careers.

The Secretariat is hosted by the World Bank, but its openings are listed on GPE's own Drupal page
(server-rendered view `gpejobs`: one row per opening, a link to the posting and an "Application
deadline"), which answers plain script requests. The second table on that page, "Jobs with GPE
partners" (IRC, DT Global ...), is other organizations' vacancies and is NOT read. When nothing is
open the table holds a single "No jobs available" row (the state when this module was written, so the
row layout below is untested against a live posting: title link in the first cell, deadline text in
the second). The posting page is read for the description. The page states a date, no time or zone,
so only `deadline` is set. Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board."""
from scraper.boards import roles
from scraper.common import TIMEOUT, html_text, iso_date, job, session, soup

ORG = "GPE"
PAGE = "https://www.globalpartnership.org/careers"


def fetch():
    r = session.get(PAGE, timeout=TIMEOUT)
    r.raise_for_status()
    view = soup(r.text).select_one("div.gpejobs")
    if view is None:
        raise RuntimeError("GPE careers page has no 'Jobs at GPE' table")
    out = []
    for tr in view.select("tbody tr"):
        a = tr.find("a", href=True)
        if a is None:  # "No jobs available"
            continue
        url = a["href"] if a["href"].startswith("http") else "https://www.globalpartnership.org" + a["href"]
        cells = tr.find_all("td")
        deadline = iso_date(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else ""
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], a.get_text(" ", strip=True), url,
                       unit="GPE Secretariat", deadline=deadline))
    return roles(ORG, out)


def describe(j):
    r = session.get(j["url"], timeout=TIMEOUT)
    r.raise_for_status()
    return html_text(r.text)
