"""UNICEF - jobs.unicef.org. Search pages (5 cards each) carry location / category /
closing date, but CloudFront WAF starts answering 202 challenges after a burst of
requests. The sitemap lists every open posting, so anything the search pages could
not deliver is still added (title derived from the URL slug)."""
import re
import time

from scraper.common import session, job, iso_date, soup, text, TIMEOUT

ORG = "UNICEF"
SITE = "https://jobs.unicef.org"


def _page(n):
    for wait in (0, 8, 20):
        time.sleep(wait or 1.0)
        r = session.get(SITE + "/jobs/search", params={"page": n}, timeout=TIMEOUT)
        if r.status_code == 200:
            return r.text
        if r.status_code != 202:  # 202 = WAF challenge
            r.raise_for_status()
    return None


def _slug(url):
    return url.rstrip("/").rsplit("/", 1)[-1]


def fetch():
    out, seen = [], set()
    for n in range(1, 120):
        html = _page(n)
        if html is None:
            break
        cards = soup(html).select("article.job-search-results-card-col")
        new = 0
        for c in cards:
            a = c.select_one(".job-search-results-card-title a[href]")
            if not a or _slug(a["href"]) in seen:
                continue
            seen.add(_slug(a["href"]))
            new += 1
            cats = [text(x) for x in c.select(".job-component-category span")]
            closing = text(c.select_one(".job-component-closing-at span"))
            closing = re.sub(r"^Closing at:\s*", "", closing).split(" - ")[0]
            out.append(job(ORG, _slug(a["href"]), re.sub(r",?\s*#\s*\d+\s*$", "", text(a)),
                           a["href"], location=text(c.select_one(".job-component-location span")),
                           unit=", ".join(cats[:3]), deadline=iso_date(closing)))
        if not cards or not new:
            break

    r = session.get(SITE + "/sitemap.xml", timeout=TIMEOUT)
    r.raise_for_status()
    for loc, lastmod in re.findall(r"<loc>(%s/jobs/[^<]+)</loc>\s*(?:<lastmod>([^<]*)</lastmod>)?"
                                   % re.escape(SITE), r.text):
        slug = _slug(loc)
        if slug in seen or slug == "search":
            continue
        seen.add(slug)
        title = re.sub(r"-\d{5,}-.*$", "", slug).replace("-", " ").strip().capitalize()
        out.append(job(ORG, slug, title, loc, posted=iso_date(lastmod or "")))
    if not out:
        raise RuntimeError("no UNICEF jobs found")
    return out
