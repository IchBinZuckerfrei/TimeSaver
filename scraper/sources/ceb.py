"""Council of Europe Development Bank - SAP SuccessFactors career site jobs.coebank.org
(jobs2web, classic /search/ results table with title and location only).

Each posting page is read (one request per job; usually only a few are open): schema.org
datePosted gives the posted date, the text gives the grade ("Grade and salary: A6-A7") and
the deadline ("... via CEB Careers by midnight Paris time on 20 January 2027"); the
description is passed on.

Closing time: deadline_at = 23:59 Paris time on that date, only when the sentence states
"midnight Paris time"; otherwise the deadline is left for the description step.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, local_instant, pmap, session, successfactors

ORG = "CEB"
BASE = "https://jobs.coebank.org"
TZ = "Europe/Paris"
# "by midnight Paris time on 20 January 2027"
DEADLINE = re.compile(r"midnight\s*\(?Paris time\)?,?\s*(?:on\s+)?(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})",
                      re.I)
GRADE = re.compile(r"Grade(?:\s+and\s+salary)?\s*:\s*([A-Z]{1,2}\s?\d{1,2}(?:\s*[-–/]\s*[A-Z]{0,2}\s?\d{1,2})?)")
# schema.org datePosted, e.g. "Thu Nov 26 00:00:00 UTC 2026"
POSTED = re.compile(r"[A-Za-z]{3}\s+([A-Za-z]{3})\s+(\d{1,2})\s+[\d:]+\s+\S+\s+(\d{4})")


def _page(url):
    try:
        r = session.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception:
        return {}  # the page is optional
    s = BeautifulSoup(r.text, "lxml")
    out = {}
    el = s.select_one("[itemprop=datePosted]")
    m = POSTED.search((el.get("content") or el.get_text()) if el is not None else "")
    if m:
        out["posted"] = iso_date("%s %s %s" % (m.group(2), m.group(1), m.group(3)))
    desc = s.select_one(".jobdescription") or s.select_one("[itemprop=description]")
    if desc is None:
        return out
    out["description"] = str(desc)
    text = " ".join(desc.get_text(" ").split())
    m = DEADLINE.search(text)
    if m:
        out["deadline"] = iso_date("%s %s %s" % m.groups())
        if out["deadline"]:
            out["deadline_at"] = local_instant(out["deadline"], "23:59", TZ)
    m = GRADE.search(text)
    if m:
        out["grade"] = re.sub(r"\s*([-–/])\s*", r"\1", m.group(1))
    return out


def fetch():
    jobs = successfactors(ORG, BASE, dayfirst=True)
    for j, page in zip(jobs, pmap(_page, [j["url"] for j in jobs], workers=4)):
        for k in ("posted", "deadline", "deadline_at", "grade", "description"):
            if page.get(k):
                j[k] = page[k]
    return jobs
