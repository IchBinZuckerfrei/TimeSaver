"""Education Analytics - edanalytics.org/careers (server-rendered "Open Positions" band).

Each position is a .cell with a title link to the Paylocity posting
(recruiting.paylocity.com/recruiting/jobs/Details/<id>/EDUCATION-ANALYTICS-INC/...) and a short
summary. Paylocity's list is not read; the page is the list. Dates and locations are not on the
page (the summary sometimes says remote / Madison, WI), so location is taken from the Paylocity
page lazily in describe() only as part of the text. With no positions the band may be missing:
the module returns [] only if the page still has the "Open Positions" heading."""
import re

from scraper.boards import roles
from scraper.common import get, job, page_describe as describe, soup, text  # noqa: F401

ORG = "Education Analytics"
PAGE = "https://www.edanalytics.org/careers"


def fetch():
    s = soup(get(PAGE).text)
    band = s.select_one(".open-positions-band")
    if band is None:
        if "open positions" in text(s).lower():
            return []
        raise RuntimeError("edanalytics.org/careers: Open Positions section not found (layout changed?)")
    out = []
    for cell in band.select(".cell"):
        a = cell.select_one("h3 a[href]")
        if not a:
            continue
        url = a["href"].split("?")[0]
        m = re.search(r"/Details/(\d+)/", url)
        summary = text(cell.select_one("p"))
        loc = "Remote (US)" if re.search(r"(?i)\bremote\b", summary) else ""
        out.append(job(ORG, m.group(1) if m else url, text(a), url, location=loc))
    return roles(ORG, out)
