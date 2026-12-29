"""UNITAR vacancy announcements (Drupal page, plain HTML).

The page lists open vacancies grouped by category (fixed-term staff, consultant,
trainee, ...) plus a block of standing rosters (marked standing: run.standing_deadline).
Deadlines are dates only (no closing time or zone on the list or posting pages; the
e-recruitment site needs a login), so deadline_at is left blank.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, iso_date, job, session

ORG = "UNITAR"
BASE = "https://unitar.org/vacancy-announcements"

GRADE_RE = re.compile(r"\b((?:P|D|G|NO)-?\s?\d|ASG|USG)\b")
CATEGORY_GRADE = {
    "consultant/individual contractor": "Consultant",
    "trainee": "Intern",
}


def _grade(title, category):
    m = GRADE_RE.search(title)
    if m:
        g = m.group(1).replace(" ", "")
        return g if "-" in g or not g[-1].isdigit() else re.sub(r"(\D+)(\d)", r"\1-\2", g)
    return CATEGORY_GRADE.get(category.lower(), category)


def _id(href):
    m = re.search(r"/(\d+)/?$", href)
    return m.group(1) if m else href


def fetch():
    out, url, pages = [], BASE, 0
    while url and pages < 20:
        r = session.get(url, timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        for li in soup.select("li.item-vacancy"):
            a = li.select_one(".views-field-title a")
            if not a:
                continue
            href = urljoin(BASE, a["href"])
            title = a.get_text(" ", strip=True)
            group = li.find_parent("div", class_="item-list")
            h3 = group.find("h3") if group else None
            category = h3.get_text(" ", strip=True) if h3 else ""
            is_roster = "/roster/" in href
            loc = li.select_one(".views-field-duty-station .field-content")
            dl = li.select_one(".views-field-deadline .field-content")
            out.append(job(
                ORG, _id(href), title, href,
                location=loc.get_text(" ", strip=True) if loc else "",
                grade="Roster" if is_roster and not category else _grade(title, category),
                unit="Roster" if is_roster else "",
                deadline=iso_date(dl.get_text(" ", strip=True)) if dl else ""))
            if is_roster or re.search(r"(?i)\broster\b", title):
                out[-1]["standing"] = True
        nxt = soup.select_one("li.pager__item--next a, a[rel=next]")
        url = urljoin(url, nxt["href"]) if nxt else None
        pages += 1
    return out
