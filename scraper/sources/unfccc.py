"""UNFCCC secretariat -- own recruitment site (not on careers.un.org).

Official listing: https://unfccc.int/secretariat/employment/recruitment
("Current openings" table: Job Title | Level | Programme | Application period |
Announcement No.). The whole unfccc.int site sits behind Imperva/Incapsula bot
protection, which answers plain scripted requests with an "Incapsula incident"
page. We do not try to get around that: if the block page comes back, fetch()
raises a clear error (the runner then keeps the last known postings).

The parser is written generically against the documented table columns, so it
works if/when the page is served normally (e.g. from GitHub Actions IPs).
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, job, session

ORG = "UNFCCC"
URL = "https://unfccc.int/secretariat/employment/recruitment"

DATE_RE = re.compile(r"\d{1,2}[ ./-](?:\d{1,2}|[A-Za-z]{3,9})[ ./-]\d{4}")


def _date(text):
    t = text.strip().replace(".", "/")
    return iso_date(t, formats=("%d/%m/%Y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%Y-%m-%d"))


def _col(headers, *keys):
    for i, h in enumerate(headers):
        if any(k in h for k in keys):
            return i
    return None


def fetch():
    r = session.get(URL, timeout=TIMEOUT)
    if "Incapsula" in r.text[:2000] or "_Incapsula_Resource" in r.text:
        raise RuntimeError("unfccc.int returned an Imperva/Incapsula bot-protection page "
                           f"(HTTP {r.status_code}); listing not reachable from this host")
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    out = []
    for table in soup.find_all("table"):
        head = table.find("tr")
        if not head:
            continue
        headers = [c.get_text(" ", strip=True).lower() for c in head.find_all(["th", "td"])]
        i_title = _col(headers, "title", "position")
        if i_title is None:
            continue
        i_level = _col(headers, "level", "grade")
        i_prog = _col(headers, "programme", "division", "unit")
        i_period = _col(headers, "period", "deadline", "closing")
        i_ref = _col(headers, "announcement", "vacancy no", "reference")
        i_loc = _col(headers, "duty station", "location")
        for tr in table.find_all("tr")[1:]:
            cells = tr.find_all(["td", "th"])
            if len(cells) <= i_title:
                continue
            txt = [c.get_text(" ", strip=True) for c in cells]
            a = cells[i_title].find("a", href=True) or tr.find("a", href=True)
            title = txt[i_title]
            if not title:
                continue
            ref = txt[i_ref] if i_ref is not None and i_ref < len(txt) else ""
            period = txt[i_period] if i_period is not None and i_period < len(txt) else ""
            dates = DATE_RE.findall(period)
            posted = _date(dates[0]) if len(dates) >= 2 else ""
            deadline = _date(dates[-1]) if dates else ""
            href = urljoin(URL, a["href"]) if a else URL
            out.append(job(
                ORG, ref or href, title, href,
                location=txt[i_loc] if i_loc is not None and i_loc < len(txt) else "Bonn, Germany",
                grade=txt[i_level] if i_level is not None and i_level < len(txt) else "",
                unit=txt[i_prog] if i_prog is not None and i_prog < len(txt) else "",
                posted=posted, deadline=deadline))
    if not out and "opening" not in r.text.lower():
        raise RuntimeError("UNFCCC recruitment page layout not recognised")
    return out
