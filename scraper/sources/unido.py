"""UNIDO - SAP SuccessFactors career site (careers.unido.org), HTML search results.

Columns on the results table: Title | Location | Category | Grade | Application Deadline.
"""
import re
from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, job, session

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
    return sf_search(ORG, BASE)
