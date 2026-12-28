"""Asian Development Bank - HTML tables on the Current Opportunities page (Drupal view,
one table per staff category; all vacancies on one page, no pagination).

Closing time: the page (and every vacancy notice) states applications close at
"11:59 p.m., Manila time, on the specified closing date"; we read that rule from
the page text and only set deadline_at while it is still stated there.

Since 2026-12-14 the page answers scripts with a Cloudflare challenge (403). Then we read ADB's own
vacancy feed instead (FEED: the "Jobs" feed linked from adb.org/rss, a FeedBurner copy of
adb.org/rss/vacancy, which is challenged too). It has title, link, posted date, department and
closing date, but no grade, location or closing time: a posting already listed keeps those from its
last page read; a new one has them empty until the page answers again."""
import json
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from scraper.common import Later, html_text, session, job, iso_date, local_instant, _hhmm, TIMEOUT

ORG = "ADB"
PAGE = "https://www.adb.org/work-with-us/careers/current-opportunities"
TZ = "Asia/Manila"
# "Applications should be submitted in English no later than 11:59 p.m., Manila time, ..."
RULE = re.compile(r"no later than\s+(\d{1,2}:\d{2}\s*[ap]\.?\s*m\.?),?\s+Manila time", re.I)
FEED = "https://feeds.feedburner.com/adb_jobs"
# "ADB has a vacancy for the position of X in the Y Department . The deadline for submitting
# applications is on 04-JAN-2027."
FEED_UNIT = re.compile(r"\bin the (.+?)\s*\.\s*The deadline", re.S)
FEED_DEADLINE = re.compile(r"deadline for submitting applications is on (\d{1,2}-[A-Za-z]{3}-\d{4})", re.I)
DATA = Path(__file__).resolve().parents[2] / "docs" / "data" / "jobs.json"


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
    try:
        return _page()
    except requests.HTTPError as e:
        if e.response is None or e.response.status_code != 403:
            raise
    print("ADB: careers page refused (%s); reading the vacancy feed" % PAGE)
    return _feed()


def describe(j):
    """The posting page; while Cloudflare challenges it, details.py holds the posting (no try counted)."""
    r = session.get(j["url"], timeout=TIMEOUT)
    if r.status_code == 403 and r.headers.get("cf-mitigated") == "challenge":
        raise Later("ADB posting page challenged")
    r.raise_for_status()
    return html_text(r.text)


def _feed():
    r = session.get(FEED, timeout=TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.content, "xml")
    if not soup.find("channel"):
        raise RuntimeError("ADB vacancy feed has no channel")
    try:
        prev = {j["id"]: j for j in json.loads(DATA.read_text())["jobs"] if j["org"] == ORG}
    except (OSError, ValueError, KeyError):
        prev = {}
    out = []
    for item in soup.find_all("item"):
        link = item.find("link")
        href = link.get_text(strip=True) if link else ""
        m = re.search(r"/careers/(\d+)", href)
        if not m:  # the feed also carries outreach pages (/node/...)
            continue
        desc = " ".join((item.find("description").get_text(" ") if item.find("description") else "").split())
        unit = FEED_UNIT.search(desc)
        deadline = FEED_DEADLINE.search(desc)
        pub = item.find("pubDate")
        old = prev.get("%s:%s" % (ORG, m.group(1)), {})
        deadline = iso_date(deadline.group(1)) if deadline else old.get("deadline", "")
        out.append(job(ORG, m.group(1), item.find("title").get_text(" ", strip=True), href,
                       location=old.get("location", ""), grade=old.get("grade", ""),
                       unit=unit.group(1) if unit else old.get("unit", ""),
                       posted=iso_date(pub.get_text(strip=True)) if pub else old.get("posted", ""),
                       deadline=deadline,
                       deadline_at=old.get("deadline_at", "") if old.get("deadline") == deadline else ""))
    return out


def _page():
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
