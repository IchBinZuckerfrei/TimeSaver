"""Intuit - jobs.intuit.com/search-jobs (Radancy / TalentBrew, server-rendered). Results come 15 a
page (?p=N, ~585 openings); each tile gives title, location and the posting URL (the tile's
data-category is wrong for many tiles, so no unit). The list has no dates; describe() reads the posting page's job-description section."""
import re

from scraper.boards import roles
from scraper.common import get, job, soup, text

ORG = "Intuit"
BASE = "https://jobs.intuit.com"


def fetch():
    out, seen, page, pages = [], set(), 1, None
    while pages is None or page <= pages:
        s = soup(get(BASE + "/search-jobs", params={"p": page}).text)
        box = s.select_one("#search-results")
        if box is None:
            raise RuntimeError("jobs.intuit.com: results container is gone")
        pages = int(box.get("data-total-pages") or 1)
        tiles = s.select("#search-results-list li a.sr-item[href]")
        if not tiles:
            break
        for a in tiles:
            m = re.search(r"/(\d+)$", a["href"])
            jid = m.group(1) if m else a["href"]
            if jid in seen:
                continue
            seen.add(jid)
            out.append(job(ORG, jid, text(a.select_one("h2")), BASE + a["href"],
                           location=text(a.select_one(".job-location"))))
        page += 1
    if not out:
        raise RuntimeError("jobs.intuit.com: no postings parsed")
    return roles(ORG, out)


def describe(j: dict) -> str:
    s = soup(get(j["url"]).text)
    return text(s.select_one("section.job-description"))
