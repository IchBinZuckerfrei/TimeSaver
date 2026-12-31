"""UK AI Security Institute (AISI) - Greenhouse board "aisi" plus Civil Service roles.

aisi.gov.uk/careers renders "Technical roles" in the browser from the Greenhouse board
(EU-hosted, job-boards.eu.greenhouse.io/aisi; boards-api.greenhouse.io serves it), with full
descriptions and no deadlines. Below that, a Webflow list (.careers-card-wrapper) holds roles
advertised on Civil Service Jobs: title, team, location and a one-paragraph summary. Civil
Service Jobs answers scripted requests with a "real person" check, so those postings are never
fetched; describe() returns the card summary instead. Moved here from the 国际组织 tab at the
user's request (2026-12-31: 「UK AISI也是挪」); the many "Expression of Interest" postings go, as on every
Private Sector board (boards.roles)."""
import re

from scraper.boards import greenhouse, roles
from scraper.common import get, job, soup, text

ORG = "UK AISI"
PAGE = "https://www.aisi.gov.uk/careers"


def _civil_service():
    s = soup(get(PAGE).text)
    out = []
    for c in s.select(".careers-card-wrapper"):
        a = c.select_one("a[href]")
        title = text(c.select_one(".careers-role-title")) or text(a)
        if not a or not title:
            continue
        m = re.search(r"vxvac=(\d+)", a["href"])
        tags = [text(p) for p in c.select(".flex_tags p") if text(p) not in ("", "•")]
        summary = text(c.select_one("p.text-size-sm"))
        out.append(job(ORG, "csj-" + (m.group(1) if m else re.sub(r"\W+", "-", title.lower())),
                       title, a["href"],
                       location=tags[-1] if len(tags) > 1 else "",
                       unit=tags[0] if tags else "",
                       description=summary))
    return out


def describe(job):
    """Greenhouse postings carry their description; Civil Service Jobs pages are not fetched."""
    return ""


def fetch():
    return roles(ORG, greenhouse(ORG, "aisi", tz="Europe/London") + _civil_service())
