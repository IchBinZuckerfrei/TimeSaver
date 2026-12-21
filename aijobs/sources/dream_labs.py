"""Dream Labs - its own careers page (dreamlabs.ai/careers, server-rendered). Roles have no page
of their own (applications go by email), so the one-line description on the list is all there is.
Watch list."""
import re

from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Dream Labs"
CAREERS = "https://dreamlabs.ai/careers/"


def fetch():
    out = []
    for group in soup(get(CAREERS).text).select("section.roles .group"):
        for a in group.select("a.role"):
            t, d, loc = a.select_one(".t"), a.select_one(".d"), a.select_one(".loc")
            line = text(d) if d else ""
            if d:
                d.extract()
            title = text(t) if t else ""
            out.append(job(ORG, re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"), title, CAREERS,
                           location=text(loc) if loc else "", unit=group.get("data-team") or "",
                           description=line))
    return roles(ORG, out)
