"""The Bridgespan Group - Oracle Taleo Business Edition career section
(phh.tbe.taleo.net/phh01, org THEBRIDG12, cws 40), which bridgespan.org/careers-at-bridgespan
links to.

The search page is server-rendered: one accordion entry per requisition with title and
location. The posting page (viewRequisition?rid=) is server-rendered text with location and
(when stated) the salary range, then the description. No grade or closing date is published. Moved here from the 国际组织 tab at the user's request
(2026-12-31, 「bridgespan 在private」); expressions of interest go (boards.roles), as on every Private Sector board."""
from urllib.parse import parse_qs, urlparse

from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Bridgespan"
BASE = "https://phh.tbe.taleo.net/phh01/ats/careers/v2/"
PARAMS = {"org": "THEBRIDG12", "cws": "40"}


def fetch():
    s = soup(get(BASE + "searchResults", params=PARAMS).text)
    out = []
    for info in s.select(".oracletaleocwsv2-accordion-head-info"):
        a = info.select_one("a[href*='rid=']")
        if not a:
            continue
        rid = parse_qs(urlparse(a["href"]).query).get("rid", [""])[0]
        loc = info.find("div")
        out.append(job(ORG, rid, text(a), a["href"], location=text(loc) if loc else ""))
    if not out:
        raise RuntimeError("Bridgespan Taleo list is empty or its layout changed")
    return roles(ORG, out)


def describe(j):
    s = soup(get(j["url"]).text)
    body = s.select_one("main") or s.select_one("body")
    t = text(body)
    return t.split("Apply Now", 1)[-1].strip() if "Apply Now" in t else t
