"""Islamic Development Bank - SAP SuccessFactors career site careers.isdb.org (jobs2web, en_GB).

The search page shows jobs as tiles (li.job-tile[data-url]), not the results table that
successfactors() reads, so they are parsed here: a.jobTitle-link, Requisition ID
(customfield1) and a country code as location; 25 tiles per page (?startrow=).

Each posting page is read (one request per job; usually a handful): its OVERVIEW block gives
Department, Location ("Dakar, Senegal"), Job Grade ("E2"), Contract Type and
"Closing Date: 10-Jan-2027"; schema.org datePosted gives the posted date. The description is
passed on.

Closing time: postings state the date only, so deadline_at stays empty.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, get, iso_date, job, pmap, session

ORG = "IsDB"
BASE = "https://careers.isdb.org"
LABELS = ("Business Unit", "Complex/Directorate", "Complex", "Department", "Division/Section",
          "Country", "Location", "Job Grade", "Contract Type", "Closing Date", "Job Title")
LABEL = re.compile(r"\b(%s)\s*:" % "|".join(re.escape(x) for x in LABELS))
# schema.org datePosted, e.g. "Sun Dec 13 00:00:00 UTC 2026"
POSTED = re.compile(r"[A-Za-z]{3}\s+([A-Za-z]{3})\s+(\d{1,2})\s+[\d:]+\s+\S+\s+(\d{4})")


def _tiles():
    out, seen, start = [], set(), 0
    while True:
        s = BeautifulSoup(get(BASE + "/search/", params={"q": "", "startrow": start,
                                                          "locale": "en_GB"}).text, "lxml")
        tiles = s.select("li.job-tile[data-url]")
        new = 0
        for li in tiles:
            m = re.search(r"/(\d+)/?$", li["data-url"])
            jid = m.group(1) if m else li["data-url"]
            if jid in seen:
                continue
            seen.add(jid)
            new += 1
            a = li.select_one("a.jobTitle-link")
            loc = li.select_one("[id$=-desktop-section-location-value]")
            out.append(job(ORG, jid, a.get_text(" ", strip=True) if a else "",
                           BASE + li["data-url"],
                           location=loc.get_text(" ", strip=True) if loc else ""))
        start += len(tiles)
        if not tiles or not new or len(tiles) < 25:
            return out


def _page(url):
    """Overview fields, posted date and description HTML from the posting page; {} on failure."""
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
    head = re.split(r"JOB PURPOSE", text, maxsplit=1)[0]
    parts = LABEL.split(head)  # [before, label, value, label, value, ...]
    fields = {}
    for label, value in zip(parts[1::2], parts[2::2]):
        fields.setdefault(label, value.strip(" ,;"))
    out["grade"] = fields.get("Job Grade", "")
    out["location"] = fields.get("Location", "")
    out["unit"] = fields.get("Department", "")
    out["deadline"] = iso_date(fields.get("Closing Date", ""), dayfirst=True)
    return out


def fetch():
    jobs = _tiles()
    for j, page in zip(jobs, pmap(_page, [j["url"] for j in jobs], workers=4)):
        for k in ("posted", "grade", "location", "unit", "deadline", "description"):
            if page.get(k):
                j[k] = page[k]
    return jobs
