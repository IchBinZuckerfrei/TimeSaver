"""UNIDO - SAP SuccessFactors career site (careers.unido.org), HTML search results.

Columns on the results table: Title | Location | Category | Grade | Application Deadline.
Each posting page states the closing time and zone, e.g.
"Application Deadline: 14-Jan-2027 , 11:59 PM (Vienna, Austria time)" (also for field
posts), which gives deadline_at.
"""
import re
import zoneinfo
from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, _hhmm, job, local_instant, pmap, session

ORG = "UNIDO"
BASE = "https://careers.unido.org"


def _date(text, fmts=("%d/%m/%Y", "%d-%b-%Y", "%d %b %Y", "%b %d, %Y", "%Y-%m-%d")):
    text = (text or "").strip()
    for f in fmts:
        try:
            return datetime.strptime(text, f).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


DEADLINE_RE = re.compile(r"Application Deadline:\s*(\d{1,2}-[A-Za-z]{3}-\d{4})\s*,?\s*"
                         r"(\d{1,2}\s*:\s*\d{2}\s*[AP]\.?M\.?)?\s*\(([^()]*?)\s+time\)", re.I)


def _city_zone(place):
    """'Vienna, Austria' -> 'Europe/Vienna' (IANA zone whose city part matches), else ''."""
    city = place.split(",")[0].strip().lower().replace(" ", "_")
    for z in sorted(zoneinfo.available_timezones()):
        if city and z.lower().rsplit("/", 1)[-1] == city:
            return z
    return ""


def _deadline_at(page_text, deadline):
    m = DEADLINE_RE.search(page_text or "")
    if not m or not m.group(2):
        return ""
    date = _date(m.group(1)) or deadline
    tz = _city_zone(m.group(3))
    hhmm = _hhmm(re.sub(r"\s+", "", m.group(2)))
    return local_instant(date, hhmm, tz) if tz and hhmm else ""


def _closing(j):
    try:
        r = session.get(j["url"], timeout=TIMEOUT)
        r.raise_for_status()
    except Exception:
        return ""  # the exact time is optional
    return _deadline_at(BeautifulSoup(r.text, "lxml").get_text(" ", strip=True), j["deadline"])


def sf_search(org, base, max_jobs=3000):
    """Scrape a SuccessFactors Career Site Builder /search/ results table (all pages).

    Columns are mapped through the table header labels, since each site configures
    its own (e.g. 'Grade', 'Closing date', 'Department')."""
    out, seen, start, total = [], set(), 0, None
    while start < max_jobs:
        r = session.get(base + "/search/", params={
            "q": "", "sortColumn": "referencedate", "sortDirection": "desc",
            "startrow": start}, timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        if total is None:
            m = re.search(r"Results\s*<b>[^<]*</b>\s*\S+\s*<b>(\d+)</b>", r.text)
            total = int(m.group(1)) if m else 0
        labels = {}
        for th in soup.select("#search-results-header th[id^=hdr]"):
            labels[th["id"][3:].lower()] = th.get_text(" ", strip=True).lower()
        rows = soup.select("tr.data-row")
        if not rows:
            break
        for tr in rows:
            a = tr.select_one("a.jobTitle-link")
            if not a:
                continue
            href = urljoin(base, a["href"])
            m = re.search(r"/(\d+)/?$", href)
            jid = m.group(1) if m else href
            if jid in seen:
                continue
            seen.add(jid)
            fields = {}
            for td in tr.find_all("td"):
                for c in td.get("class") or []:
                    if c.startswith("col") and c != "colTitle":
                        lab = labels.get(c[3:].lower(), c[3:].lower())
                        fields[lab] = td.get_text(" ", strip=True)
            grade = unit = deadline = location = ""
            for lab, val in fields.items():
                if "grade" in lab or "level" in lab:
                    grade = val
                elif "deadline" in lab or "closing" in lab:
                    deadline = _date(val)
                elif lab == "location":
                    location = val
                elif any(k in lab for k in ("department", "division", "sector", "unit", "office")):
                    unit = val
            d = tr.select_one("span.jobDate")
            posted = _date(d.get_text(" ", strip=True)) if d else ""
            out.append(job(org, jid, a.get_text(" ", strip=True), href, location=location,
                           grade=grade, unit=unit, posted=posted, deadline=deadline))
        start += len(rows)
        if total and start >= total:
            break
    return out


def fetch():
    jobs = sf_search(ORG, BASE)
    for j, at in zip(jobs, pmap(_closing, jobs, workers=4)):
        j["deadline_at"] = at
        if at:
            j["deadline"] = at[:10]  # the page's date (local to the stated zone)
    return jobs
