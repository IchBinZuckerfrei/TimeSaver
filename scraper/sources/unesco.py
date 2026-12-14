"""UNESCO - SAP SuccessFactors career site (careers.unesco.org), HTML search results.

Columns on the results table: Title | Location | Type of post | Grade | Closing date.
Each posting page states the closing time rule next to the date, e.g.
"Application deadline (Midnight Paris Time) : 15/01/2027", "(Midnight UTC−5 Time)",
"(Midnight UTC±0 (UTC) Time)", or in French "Date limite de candidature (minuit, heure de
Paris)". Midnight is read as 23:59 on the closing date in that zone; postings that name no
zone (e.g. "(Midnight)" or "Multiple Time") get no deadline_at.
"""
import re
import zoneinfo
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, job, local_instant, pmap, session

ORG = "UNESCO"
BASE = "https://careers.unesco.org"


def _date(text, fmts=("%d/%m/%Y", "%d-%b-%Y", "%d %b %Y", "%b %d, %Y", "%Y-%m-%d")):
    text = (text or "").strip()
    for f in fmts:
        try:
            return datetime.strptime(text, f).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


DEADLINE_RE = re.compile(
    r"(?:application deadline|date limite de candidature|fecha l[ií]mite[^(:]*)\s*"
    r"\(\s*(?:midnight|minuit|medianoche)\s*,?\s*((?:[^()]|\([^()]*\))*)\)", re.I)
OFFSET_RE = re.compile(r"\bUTC\s*([+\-\u2212\u00b1])\s*(\d{1,2})(?::?(\d{2}))?")
CITY_ZONES = {"paris": "Europe/Paris", "parís": "Europe/Paris"}


def _city_zone(name):
    """'Bangkok' -> 'Asia/Bangkok' (IANA zone whose city part matches), else ''."""
    key = name.strip().lower()
    if key in CITY_ZONES:
        return CITY_ZONES[key]
    key = key.replace(" ", "_")
    for z in sorted(zoneinfo.available_timezones()):
        if z.lower().rsplit("/", 1)[-1] == key:
            return z
    return ""


def _deadline_at(page_text, deadline):
    """Closing instant from the posting's 'Application deadline (Midnight <zone> Time)'."""
    m = DEADLINE_RE.search(page_text or "")
    if not m or not deadline:
        return ""
    zone = re.sub(r"(?i)^(heure|hora)\s+(de\s+|d')?|\s*time$", "", m.group(1).strip()).strip()
    off = OFFSET_RE.search(zone)
    if off:
        sign = -1 if off.group(1) in "-\u2212" else 1
        tz = timezone(sign * timedelta(hours=int(off.group(2)), minutes=int(off.group(3) or 0)))
        dt = datetime.strptime(deadline + " 23:59", "%Y-%m-%d %H:%M").replace(tzinfo=tz)
        return dt.isoformat(timespec="seconds")
    if not zone or not re.fullmatch(r"[A-Za-zÀ-ÿ' .-]+", zone):
        return ""
    tz = _city_zone(zone)
    return local_instant(deadline, "23:59", tz) if tz else ""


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
    return jobs
