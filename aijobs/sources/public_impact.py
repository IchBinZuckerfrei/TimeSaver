"""Public Impact - own page publicimpact.com/apply/ (publicimpact.com/careers/ is a 404).

The page says "If we have open positions, you'll see links below": each opening is a link to the
ClearCompany application page (publicimpact.clearcompany.com/careers/jobs/<uuid>/apply), whose list
(publicimpact.clearcompany.com/careers) is client-rendered and empty to a script. Today the page has
only the "General Open Application" link, which boards.roles drops, so the module returns []
(checked 2026-12-31). Title = link text; no location, dates or description (the ClearCompany pages
are JS-rendered). The page without its "Apply" heading raises."""
from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Public Impact"
PAGE = "https://publicimpact.com/apply/"


def fetch():
    s = soup(get(PAGE).text)
    if text(s.select_one("main h1")) != "Apply":
        raise RuntimeError("Public Impact apply page layout changed")
    out = []
    for a in s.select('main a[href*="clearcompany.com/careers/jobs/"]'):
        href = a["href"]
        out.append(job(ORG, href.split("/careers/jobs/")[1].split("/")[0], text(a), href.split("?")[0]))
    return roles(ORG, out)
