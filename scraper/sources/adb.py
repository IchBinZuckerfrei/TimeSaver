"""Asian Development Bank - HTML tables on the Current Opportunities page (Drupal view,
one table per staff category; all vacancies on one page, no pagination).

Closing time: the page (and every vacancy notice) states applications close at
"11:59 p.m., Manila time, on the specified closing date"; we read that rule from
the page text and only set deadline_at while it is still stated there."""
import re

from bs4 import BeautifulSoup

from scraper.common import session, job, iso_date, local_instant, _hhmm, TIMEOUT

ORG = "ADB"
PAGE = "https://www.adb.org/work-with-us/careers/current-opportunities"
TZ = "Asia/Manila"
# "Applications should be submitted in English no later than 11:59 p.m., Manila time, ..."
RULE = re.compile(r"no later than\s+(\d{1,2}:\d{2}\s*[ap]\.?\s*m\.?),?\s+Manila time", re.I)


def _td(tr, header_id):
    # Drupal suffixes ids per table: view-title-table-column, ...--2, ...--3
    return tr.find("td", headers=re.compile(r"^%s(--\d+)?$" % re.escape(header_id)))


def _cell(tr, header_id):
    td = _td(tr, header_id)
    return td.get_text(" ", strip=True) if td else ""


def _date(tr, header_id):
    td = _td(tr, header_id)
    if not td:
        return ""
    t = td.find("time")
    return iso_date(t["datetime"] if t and t.has_attr("datetime") else td.get_text(strip=True))


def fetch():
    r = session.get(PAGE, timeout=TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    rule = RULE.search(" ".join(soup.get_text(" ").split()))
    hhmm = _hhmm(rule.group(1)) if rule else ""
    out = []
    for table in soup.find_all("table"):
        if not table.find("th", id=re.compile(r"^view-title-table-column")):
            continue
        category = table.caption.get_text(" ", strip=True) if table.caption else ""
        for tr in table.select("tbody tr"):
            td = _td(tr, "view-title-table-column")
            a = td.find("a", href=True) if td else None
            if not a:
                continue
            href = a["href"]
            if href.startswith("/"):
                href = "https://www.adb.org" + href
            m = re.search(r"/careers/(\d+)", href)
            ref = m.group(1) if m else href
            title = re.sub(r"\s*/\s*\d+\s*$", "", a.get_text(" ", strip=True))
            grade = _cell(tr, "view-field-position-table-column")
            if category:
                grade = "%s (%s)" % (grade, category) if grade else category
            deadline = _date(tr, "view-field-date-closing-table-column")
            out.append(job(ORG, ref, title, href,
                           location=_cell(tr, "view-field-location-table-column"),
                           grade=grade,
                           unit=_cell(tr, "view-field-department-table-column"),
                           posted=_date(tr, "view-field-date-content-table-column"),
                           deadline=deadline,
                           deadline_at=local_instant(deadline, hhmm, TZ) if hhmm else ""))
    return out
