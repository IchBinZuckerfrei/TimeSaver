"""UNICEF - jobs.unicef.org. Search pages (5 cards each) carry location / category /
closing date, but CloudFront WAF starts answering 202 challenges after a burst of
requests. The sitemap lists every open posting, so anything the search pages could
not deliver is still added (title and grade derived from the URL slug; the slug keeps
the duty station, so it stays searchable)."""
import re
import time

from scraper.common import session, job, iso_date, soup, text, TIMEOUT

ORG = "UNICEF"
SITE = "https://jobs.unicef.org"

_GRADE_PATTERNS = [
    (r"\b(p|d)[ -]?([1-7])\b", lambda m: "%s-%s" % (m.group(1).upper(), m.group(2))),
    (r"\bno[ -]?([1-4abcd])\b", lambda m: "NO-%s" % m.group(1).upper()),
    (r"\bg[ -]?([1-7])\b", lambda m: "G-%s" % m.group(1)),
    (r"\bgs[ -]?([1-7])\b", lambda m: "G-%s" % m.group(1)),
    (r"\b(consultant|consultancy|consultoria|consultor|consultance)\b", lambda m: "Consultant"),
    (r"\b(intern|internship|stage|pasantia)\b", lambda m: "Intern"),
]

_UPPER = {"wash", "unicef", "ft", "ta", "hiv", "aids", "gbv", "sbc", "ict", "hr",
          "esar", "wcar", "lacr", "mena", "eapr", "rosa", "ecaro", "apr", "o/p", "op",
          "un", "ngo", "pseah", "ecd", "rmi", "sop", "dpc", "gpd", "f2f", "aap"}


def _grade(words):
    text = " ".join(words)
    for pat, fmt in _GRADE_PATTERNS:
        m = re.search(pat, text)
        if m:
            return fmt(m)
    return ""


def _title(slug):
    words = slug.split("-")
    # re-join grade tokens split by slugging: "p 3" -> "P-3", "no 2" -> "NO-2"
    text = " ".join(w.upper() if w in _UPPER else w for w in words)
    text = re.sub(r"\b(p|d|g|no) ([1-7abcd])\b", lambda m: "%s-%s" % (m.group(1).upper(), m.group(2).upper()), text)
    return text[:1].upper() + text[1:]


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
    for loc in re.findall(r"<loc>(%s/jobs/[^<]+)</loc>" % re.escape(SITE), r.text):
        slug = _slug(loc)
        if slug in seen or slug == "search":
            continue
        seen.add(slug)
        out.append(job(ORG, slug, _title(slug), loc, grade=_grade(slug.split("-"))))
    if not out:
        raise RuntimeError("no UNICEF jobs found")
    return out
