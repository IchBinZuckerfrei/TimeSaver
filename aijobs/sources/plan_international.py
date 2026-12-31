"""Plan International vacancies from jobs.plan-international.org.

The careers site (plan-international.org/about/jobs links to it) is a SAP SuccessFactors Recruiting
Marketing portal, server-rendered: /search/?q=&startrow=N lists 25 postings a page (rows
"tr.data-row": title link and the region), and every posting page (/job/<slug>/<id>/) carries
schema.org microdata (datePosted, validThrough, location) and the full text (span.jobdescription).
robots.txt allows /search/ and /job/. The list has no dates, so fetch() reads each posting page
(about 30 requests, 8 at a time) and gives the description with it; no describe() is needed.
Quirks:
- validThrough is the system's closing instant in UTC and is normally local midnight at the end of
  the closing date ("Sun Jan 03 21:00:00 UTC 2027" = 3 Jan 24:00 in Ethiopia). It is kept as
  deadline_at, and deadline is the closing date: the UTC date of that instant less 12 hours, which
  matches the "Closing Date" stated in the ad for every offset from UTC-9 to UTC+11.
- grade: the ad's own "Grade: ..." line (Hay level, "Level 14", "B2"), only where the text has one;
  postings without it keep "". Plan's ads for country offices are often open to nationals of the
  country only ("This vacancy is open to Egypt nationals"), which is stated in the text, not as a field.
- Postings are written in English, Spanish, Portuguese or French (one language per posting).
- The location is Plan's own free text ("Cairo, Egypt", "Flexible", "ROA, Brazil"); the list's
  region (e.g. "Middle East, Eastern and Southern Africa") goes in unit.
Moved here from the 国际组织 tab at the user's request (2026-12-31, 「Plan International 放private」); expressions of
interest go (boards.roles), as on every Private Sector board; national-only, French / Spanish / Portuguese ads go by
run.excluded like any other.
"""
import html
import re
from datetime import datetime, timedelta, timezone

from scraper.boards import roles
from scraper.common import TIMEOUT, html_text, iso_date, job, pmap, session, soup

ORG = "Plan International"
BASE = "https://jobs.plan-international.org"
PAGE = 25
GRADE = re.compile(r"\bGrade\s*:\s*((?:Hay\s+)?(?:Level\s*)?[A-Za-z]?\s?\d+(?:\s?\d)?[A-Za-z]?\d?)", re.I)


def _list():
    rows, seen, start, total = [], set(), 0, None
    while total is None or start < total:
        r = session.get(BASE + "/search/", params={"q": "", "sortColumn": "referencedate",
                                                    "sortDirection": "desc", "startrow": start},
                        timeout=TIMEOUT)
        r.raise_for_status()
        if total is None:
            m = re.search(r"Results\s+\d+\s+to\s+\d+\s+of\s+(\d+)", r.text)
            total = int(m.group(1)) if m else 0
        page = soup(r.text).select("tr.data-row")
        if not page:
            break
        for tr in page:
            a = tr.select_one("a.jobTitle-link")
            if not a or not a.get("href"):
                continue
            m = re.search(r"/(\d+)/?$", a["href"])
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            fac = tr.select_one(".jobFacility")
            rows.append((m.group(1), a.get_text(" ", strip=True), BASE + a["href"],
                         fac.get_text(" ", strip=True) if fac else ""))
        start += PAGE
    return rows


def _meta(page, prop):
    m = re.search(r'itemprop="%s" content="([^"]*)"' % prop, page)
    return html.unescape(m.group(1)) if m else ""


def _one(row):
    jid, title, url, region = row
    r = session.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    page = r.text
    posted = ""
    m = re.search(r'id="job-date"[^>]*>\s*<strong>Date:\s*</strong>\s*([^<]+)', page)
    if m:
        posted = iso_date(m.group(1).strip())
    deadline = deadline_at = ""
    vt = _meta(page, "validThrough")  # "Sun Jan 03 21:00:00 UTC 2027"
    try:
        dt = datetime.strptime(vt, "%a %b %d %H:%M:%S UTC %Y").replace(tzinfo=timezone.utc)
        deadline_at = dt.isoformat()
        deadline = (dt - timedelta(hours=12)).strftime("%Y-%m-%d")
    except ValueError:
        pass
    m = re.search(r'class="jobGeoLocation">(.*?)</span>', page, re.S)
    location = html.unescape(" ".join(re.sub(r"<[^>]+>", " ", m.group(1)).split())) if m else ""
    el = soup(page).select_one("span.jobdescription")
    text = html_text(str(el)) if el else ""
    g = GRADE.search(text)
    return job(ORG, jid, title, url, location=location, unit=region,
               grade=re.sub(r"(?<=\d) (?=\d)", "", " ".join(g.group(1).split())) if g else "",
               posted=posted, deadline=deadline, deadline_at=deadline_at, description=text)


def fetch():
    return roles(ORG, pmap(_one, _list()))
