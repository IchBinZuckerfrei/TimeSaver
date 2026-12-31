"""J-PAL (Abdul Latif Jameel Poverty Action Lab) - povertyactionlab.org/careers, a server-rendered
Drupal view (?page=0..N, about 10 teasers a page; each teaser has the title link
/careers/<slug>-job-<id> and a country list). The list carries no dates; the posting page opens with
"Organization / Location / Country / Education / Start Date" and its text is the description.
Caveat: the board is "J-PAL and its partner organizations": besides J-PAL's own offices
(Global, Africa, South Asia, ...) it lists posts at affiliated universities and NGOs (e.g. Good
Business Lab); the page states that the list is J-PAL's recruiting page, so all are kept."""
from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "J-PAL"
BASE = "https://www.povertyactionlab.org"


def fetch():
    out, seen = [], set()
    for page in range(0, 40):
        s = soup(get(BASE + "/careers", params={"page": page}).text)
        rows = s.select(".view-content .node--type-job")
        new = 0
        for r in rows:
            a = r.select_one(".job-teaser-title a[href]")
            if not a or a["href"] in seen:
                continue
            seen.add(a["href"])
            new += 1
            loc = "; ".join(text(li) for li in r.select(".job-teaser-country li"))
            out.append(job(ORG, a["href"].rsplit("-job-", 1)[-1], text(a), BASE + a["href"], location=loc))
        if not new:
            break
    else:
        raise RuntimeError("J-PAL: the list does not end")
    if not out:
        raise RuntimeError("J-PAL: no postings found; the page layout changed?")
    return roles(ORG, out)


def describe(j):
    s = soup(get(j["url"]).text)
    return html_text(str(s.select_one("main") or s))
