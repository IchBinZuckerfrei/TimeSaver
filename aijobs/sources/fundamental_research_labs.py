"""Fundamental Research Labs (formerly Altera) - its own careers page
(fundamentalresearchlabs.com/careers, server-rendered; each role has its own page, read by the
default describe()). Watch list."""
from urllib.parse import urljoin

from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Fundamental Research Labs"
CAREERS = "https://fundamentalresearchlabs.com/careers"


def fetch():
    out = []
    for team in soup(get(CAREERS).text).select("details.team"):
        summary = team.select_one("summary")
        for a in team.select("a.row[href^='/careers/']"):
            t = a.select_one(".t")
            if t is None:
                continue
            for s in t.select(".s"):
                s.extract()
            out.append(job(ORG, a["href"].rstrip("/").split("/")[-1], text(t), urljoin(CAREERS, a["href"]),
                           unit=text(summary) if summary else ""))
    return roles(ORG, out)
