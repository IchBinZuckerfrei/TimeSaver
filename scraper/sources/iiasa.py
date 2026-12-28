"""IIASA (International Institute for Applied Systems Analysis) - onlyfy career page
(iiasa.onlyfy.jobs; iiasa.ac.at itself answers scripted requests with a Cloudflare challenge).

The list page is server-rendered: one a[data-testid=job-card] per posting, with the title
(h3) and a "Location | Employment type | Deadline-or-'Open year-round'" line. A count line
("1-10 out of N jobs") tells whether more pages exist (?page=N). Posting pages render in the
browser, but their meta description carries the whole job text, which describe() returns.
The standing talent-pool posting is kept, marked standing (boards.standing)."""
import re

from scraper.boards import standing
from scraper.common import get, iso_date, job, soup, text

ORG = "IIASA"
BASE = "https://iiasa.onlyfy.jobs"


def fetch():
    out, seen, page, total = [], set(), 1, None
    while True:
        s = soup(get(BASE + "/en", params={"page": page} if page > 1 else None).text)
        if total is None:
            m = re.search(r"out of\s+(\d+)", text(s.select_one('[data-testid="pagination-items-count"]')))
            total = int(m.group(1)) if m else 0
        new = 0
        for a in s.select('a[data-testid="job-card"][href], a[href*="/job/"]'):
            jid = a["href"].rstrip("/").rsplit("/", 1)[-1]
            title = text(a.select_one('[data-testid="job-title"], h3'))
            if jid in seen or not title:
                continue
            seen.add(jid)
            new += 1
            info = [x.strip() for x in text(a.select_one('[data-testid="job-more-info"]')).split("|")]
            deadline = next((iso_date(x, dayfirst=True) for x in info[2:]
                             if iso_date(x, dayfirst=True)), "")
            out.append(job(ORG, jid, title, BASE + a["href"] if a["href"].startswith("/") else a["href"],
                           location=info[0] if info else "",
                           grade=info[1] if len(info) > 1 else "",
                           deadline=deadline))
        if not new or len(seen) >= total:
            break
        page += 1
    return standing(out)


def describe(job):
    """Posting pages render client-side; the meta description holds the full text."""
    m = soup(get(job["url"]).text).select_one('meta[name="description"], meta[property="og:description"]')
    return (m.get("content") or "") if m else ""
