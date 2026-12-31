"""California Competes - californiacompetes.org/about/careers/ (WordPress; the list is filtered client side,
"N Jobs Available"). The page says "there are no current openings" / "0 Jobs Available" when empty:
returns [] then. A filled list's layout is not known (none seen): without the empty-state text and
without links to /careers/<slug> postings the module raises."""
from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "California Competes"
PAGE = "https://californiacompetes.org/about/careers/"


def fetch():
    s = soup(get(PAGE).text)
    t = s.get_text(" ", strip=True)
    if "Careers at California Competes" not in t:
        raise RuntimeError("California Competes careers page layout changed")
    if "no current openings" in t.lower() or "0 Jobs Available" in t:
        return []
    out = []
    for a in s.select("a[href*='/careers/'], a[href*='/jobs/']"):
        if a["href"].rstrip("/") != PAGE.rstrip("/"):
            out.append(job(ORG, a["href"].rstrip("/").rsplit("/", 1)[-1], text(a), a["href"]))
    if not out:
        raise RuntimeError("California Competes careers page: job list not recognised")
    return roles(ORG, out)
