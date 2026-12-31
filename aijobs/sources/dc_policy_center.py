"""D.C. Policy Center - dcpolicycenter.org/jobs/ ("Work with us"). The page says "There are no open
positions at this time" when empty: returns [] then. A filled page's layout is not known (none seen):
with that sentence gone and no list of links the module raises, so a change shows up as a failing source."""
from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "D.C. Policy Center"
PAGE = "https://www.dcpolicycenter.org/jobs/"


def fetch():
    s = soup(get(PAGE).text)
    main = s.select_one("main") or s
    if "Work with us" not in main.get_text():
        raise RuntimeError("DC Policy Center jobs page layout changed")
    if "no open positions" in main.get_text().lower():
        return []
    out = []
    for a in main.select("article a[href], .entry-content a[href]"):
        if "/jobs/" in a["href"] and a["href"].rstrip("/") != PAGE.rstrip("/"):
            out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], text(a), a["href"], location="Washington, DC"))
    if not out:
        raise RuntimeError("DC Policy Center jobs page: job list not recognised")
    return roles(ORG, out)
