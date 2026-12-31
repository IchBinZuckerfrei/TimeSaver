"""Higher Ed Policy is Hiring - job board (higheredpolicyjobs.org), a server-rendered Craft CMS list.

Each posting is an <article> in #list: employer (the unit), title linking out to the employer's
own application page (UKG, Greenhouse, Workable, Idealist, a search firm ...), location bucket,
work mode, employment type and a month ("December 2026"; no day, so posted stays empty).
The list is paged with ?page=N ("Next" link until the last page). robots.txt allows it
(Content-Signal ai-train=no; this only builds a personal tracker). Descriptions come from the
external page when it is server-rendered (describe()); some are JS apps and return little."""
from scraper.boards import roles
from scraper.common import get, html_text, job, soup, text

ORG = "Higher Ed Policy Jobs"
BASE = "https://www.higheredpolicyjobs.org/"


def fetch():
    out, seen = [], set()
    for page in range(1, 40):
        s = soup(get(BASE if page == 1 else "%s?page=%d" % (BASE, page)).text)
        arts = s.select("#list article")
        if page == 1 and not arts:
            raise RuntimeError("higheredpolicyjobs.org: no postings found (layout changed?)")
        for a in arts:
            link = a.select_one("a[href]")
            h3 = a.select_one("h3")
            if not link or not h3:
                continue
            url = link["href"]
            if url in seen:
                continue
            seen.add(url)
            employer = text(a.select_one("div"))
            chips = [text(x) for x in a.select("button span")]
            out.append(job(ORG, url, text(h3), url, location=chips[0] if chips else "", unit=employer))
        if not any(text(x) == "Next" for x in s.select("a[href*='page=']")):
            break
    return roles(ORG, out)


def describe(j):
    r = get(j["url"])
    if "pdf" in r.headers.get("content-type", ""):
        return ""
    return html_text(r.text)
