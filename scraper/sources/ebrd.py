"""European Bank for Reconstruction and Development - SAP SuccessFactors career site
jobs.ebrd.com (jobs2web, classic /search/ results table: title, location, posted date).

The deadline is only on the posting page, in a two-column table at the top of the
description (Requisition ID, Office Country/City, Division, Contract Type, Contract Length,
"Posting End Date 03/01/2027", day first). Each posting page is read (one request per job,
~20); Division becomes unit and the description is passed on.

Closing time: none is stated (schema.org validThrough varies between 23:00 and 00:00 UTC
for the same kind of posting, i.e. midnight in London across GMT / BST); the user's rule
(2026-12-31) is to read the date in London time (HQ), so DEADLINE_TZ makes run.py set
deadline_at to 23:59 there.
"""
from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, pmap, session, successfactors

ORG = "EBRD"
DEADLINE_TZ = "Europe/London"  # London: a date-only deadline closes at 23:59 here (run.zone_deadline)
BASE = "https://jobs.ebrd.com"


def _page(url):
    """{label: value} from the header table + the description HTML; {} on failure."""
    try:
        r = session.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception:
        return {}  # the page is optional
    s = BeautifulSoup(r.text, "lxml")
    desc = s.select_one(".jobdescription") or s.select_one("[itemprop=description]")
    if desc is None:
        return {}
    out = {"description": str(desc)}
    for tr in desc.select("tr"):
        tds = tr.find_all("td")
        if len(tds) == 2:
            label = " ".join(tds[0].get_text(" ").replace("\u200b", "").split()).lower()
            out.setdefault(label, " ".join(tds[1].get_text(" ").split()))
    return out


def fetch():
    jobs = successfactors(ORG, BASE, dayfirst=True)
    for j, page in zip(jobs, pmap(_page, [j["url"] for j in jobs], workers=4)):
        j["deadline"] = iso_date(page.get("posting end date", ""), dayfirst=True) or j["deadline"]
        j["unit"] = page.get("division") or j["unit"]
        if page.get("description"):
            j["description"] = page["description"]
    return jobs
