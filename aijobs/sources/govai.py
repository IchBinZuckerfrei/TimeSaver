"""GovAI (Centre for the Governance of AI) - Webflow page governance.ai/opportunities.

The "Current Opportunities" section (#open) is a Webflow CMS list: one .w-dyn-item per role
or programme, with an h1 title, a short blurb and a "Read more" button to /post/<slug>. Roles
stay in that list after applications close; their blurb then says "Applications ... are now
closed" and they are dropped. Posting pages are server-rendered and read by the default
describe (page text). No structured location, grade or deadline. Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board."""
import re

from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "GovAI"
BASE = "https://www.governance.ai"
PAGE = BASE + "/opportunities"
CLOSED = re.compile(r"(?i)\b(?:are|is|now)\s+closed\b")
DROPPED = {}  # reason -> count in the last fetch (for test reports)


def fetch():
    s = soup(get(PAGE).text)
    section = s.select_one("#open") or s
    lst = section.select_one(".w-dyn-list") or s.select_one(".w-dyn-list")
    if lst is None:
        raise RuntimeError("GovAI opportunities list not found")
    out, closed = [], 0
    for it in lst.select(".w-dyn-item"):
        title = text(it.select_one("h1, h2, h3, h4"))
        links = [a for a in it.select('a[href*="/post/"]')]
        more = [a for a in links if "read more" in text(a).lower()] or links[-1:]
        if not title or not more:
            continue
        if CLOSED.search(text(it)):
            closed += 1
            continue
        href = more[0]["href"]
        url = href if href.startswith("http") else BASE + href
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1], title, url))
    DROPPED.clear()
    DROPPED["closed"] = closed
    return roles(ORG, out)
