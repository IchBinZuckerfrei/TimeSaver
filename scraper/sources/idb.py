"""Inter-American Development Bank Group (IDB, IDB Invest, IDB Lab) - SAP SuccessFactors
"Unify" career site jobs.iadb.org; staff and consultancy postings share one list.

List: successfactors_unify (POST /services/recruiting/v1/jobs, locale en_US, M/D/YY dates).
The list end date (unifiedStandardEnd) is one day after the deadline the posting states
(list 1/9/27 vs "Posting End Date: 1/8/2027 11:59 PM EST"; same on every posting checked),
so each posting page is read (one request per job, a few dozen): its header gives the stated
date, the closing time when stated, and "Company:" (IDB / IDB Invest / IDB Lab) as unit;
the description ([itemprop=description]) is passed on.

The stated date comes as "1/8/2027", "02/16/2027", "December 25th, 2026" or "December 20,"
(no year: taken from the list date). Closing time: deadline_at = the stated time in New York
time (the pages say "EST"), only when the page states one ("11:59 PM EST", "(12:00 PM EST)");
some postings give the date only. If a page can't be read, or its date doesn't fit the list
date, the list date minus one day is used, without a time.
"""
import re
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from scraper.common import (TIMEOUT, _hhmm, iso_date, local_instant, pmap, session,
                            successfactors_unify)

ORG = "IDB"
BASE = "https://jobs.iadb.org"
TZ = "America/New_York"
END = re.compile(r"Posting End Date:\s*(.{0,45})")
NUMERIC = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})")
WORDS = re.compile(r"^([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b,?\s*(\d{4})?")
TIME = re.compile(r"(\d{1,2}:\d{2}\s*[AP]\.?M\.?)\s*\)?\s*\(?E[SD]T\b", re.I)
COMPANY = re.compile(r"Company:\s*(.+?)\s+(?:Posting End Date|City)\s*:")


def _shift(date, days):
    return (datetime.strptime(date, "%Y-%m-%d") + timedelta(days=days)).strftime("%Y-%m-%d")


def _stated(snippet, listed):
    """(date, 'HH:MM' or '') from the text after "Posting End Date:"; the date only if the
    list date is that day or the next (or there is no list date)."""
    m = NUMERIC.match(snippet)
    if m:
        cands = [iso_date("%s/%s/%s" % m.groups())]
    else:
        m = WORDS.match(snippet)
        if not m:
            return "", ""
        years = [m.group(3)] if m.group(3) else (
            [listed[:4], str(int(listed[:4]) - 1)] if listed else [])
        cands = [iso_date("%s %s, %s" % (m.group(1), m.group(2), y)) for y in years]
    for date in cands:
        if date and (not listed or listed in (date, _shift(date, 1))):
            t = TIME.search(snippet)
            return date, _hhmm(t.group(1)) if t else ""
    return "", ""


def _page(url):
    """Text after "Posting End Date:", company and description from the posting page;
    {} on failure."""
    try:
        r = session.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception:
        return {}  # the page is optional
    s = BeautifulSoup(r.text, "lxml")
    text = " ".join(s.get_text(" ").split())
    out = {}
    m = END.search(text)
    if m:
        out["end"] = m.group(1)
    m = COMPANY.search(text)
    if m:
        out["unit"] = m.group(1)
    desc = s.select_one("[itemprop=description]") or s.select_one(".jobdescription")
    if desc is not None:
        out["description"] = str(desc)
    return out


def fetch():
    jobs = successfactors_unify(ORG, BASE, "en_US")
    for j, page in zip(jobs, pmap(_page, [j["url"] for j in jobs], workers=4)):
        listed = j["deadline"]
        stated, hhmm = _stated(page.get("end", ""), listed)
        if stated:
            j["deadline"] = stated
            j["deadline_at"] = local_instant(stated, hhmm, TZ) if hhmm else ""
        elif listed:
            j["deadline"], j["deadline_at"] = _shift(listed, -1), ""
        j["unit"] = page.get("unit") or j["unit"]
        if page.get("description"):
            j["description"] = page["description"]
    return jobs
