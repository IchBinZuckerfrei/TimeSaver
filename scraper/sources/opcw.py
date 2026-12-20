"""OPCW (Organisation for the Prohibition of Chemical Weapons) - Talentsoft career site
jobs.opcw.org.

List: the site's RSS export of all vacancies (/handlers/offerRss.ashx?LCID=2057). Each item has
title "2026-565 - Information Management Officer (P-3)", link, pubDate, categories
(unit/position, contract type, address) and the duties as HTML (no qualifications). Grade,
closing date ("Grade P3", "Closing Date 05/07/2026", dd/mm/yyyy) and the full text are only on
the posting page, read once per posting (a handful at a time). That page is one ASP.NET
<form>, which html_text()/page_describe would drop, hence describe() here. Posting pages
state "all vacancies will close at 22:00 The Netherlands local time on their respective
closing day", so deadline_at is 22:00 Amsterdam time when the page says so.
"""
import re
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup

from scraper.common import get, iso_date, job, local_instant, soup

ORG = "OPCW"
FEED = "https://jobs.opcw.org/handlers/offerRss.ashx?LCID=2057"
TZ = "Europe/Amsterdam"


def _after(lines, label):
    for i, line in enumerate(lines[:-1]):
        if line.strip().lower() == label.lower():
            return lines[i + 1].strip()
    return ""


def _lines(url):
    page = soup(get(url).text)
    for t in page(["script", "style", "noscript"]):
        t.decompose()
    return [x.strip() for x in page.get_text("\n").splitlines() if x.strip()]


def _text(lines):
    """The posting itself: from "General Information" to the site's closing links."""
    start = lines.index("General Information") if "General Information" in lines else 0
    end = (lines.index("OPCW General Terms and Conditions", start)
           if "OPCW General Terms and Conditions" in lines[start:] else len(lines))
    return "\n".join(lines[start:end])


def describe(job):
    return _text(_lines(job["url"]))


def _page(url):
    """(grade, deadline, deadline_at, text) from the posting page; blanks if unreadable."""
    try:
        lines = _lines(url)
    except Exception:
        return "", "", "", ""
    deadline = iso_date(_after(lines, "Closing Date"), dayfirst=True)
    stated = any("22:00" in x and "netherlands" in x.lower() for x in lines)
    at = local_instant(deadline, "22:00", TZ) if deadline and stated else ""
    return _after(lines, "Grade"), deadline, at, _text(lines)


def _grade(raw, title, contract):
    m = re.match(r"^([A-Za-z]+)[\s-]*(\d+)$", raw or "")
    if m:
        return "%s-%s" % (m.group(1).upper(), m.group(2))
    m = re.search(r"\(([PDG])-?(\d)\)", title)
    if m:
        return "%s-%s" % m.groups()
    low = (contract + " " + title).lower()
    if "intern" in low:
        return "Intern"
    if "consult" in low or "ssa" in low:
        return "Consultant"
    return raw or contract


def fetch():
    r = get(FEED)
    if b"<rss" not in r.content[:300]:
        raise RuntimeError("OPCW feed is not RSS")
    out = []
    for it in BeautifulSoup(r.content, "xml").find_all("item"):
        link = (it.find("link").get_text(strip=True) if it.find("link") else "")
        raw_title = it.find("title").get_text(" ", strip=True) if it.find("title") else ""
        m = re.match(r"^\s*(\d{4}-\d+)\s+-\s+(.*)$", raw_title)
        ref, title = (m.group(1), m.group(2).strip()) if m else ("", raw_title)
        offer = re.search(r"idOffre=(\d+)", link) or re.search(r"_(\d+)\.aspx", link)
        jid = ref or (offer.group(1) if offer else link)
        if not title or not jid:
            continue
        cats = [c.get_text(" ", strip=True) for c in it.find_all("category")]
        unit = re.sub(r"\s*-\s*\(\d+\)\s*/.*$", "", cats[0]) if cats else ""
        contract = cats[1] if len(cats) > 1 else ""
        address = cats[2] if len(cats) > 2 else ""
        if not address or "hague" in address.lower():
            address = "The Hague, Netherlands"  # HQ street address in the feed
        pub = it.find("pubDate")
        try:
            posted = parsedate_to_datetime(pub.get_text(strip=True)).strftime("%Y-%m-%d")
        except (AttributeError, TypeError, ValueError):
            posted = ""
        grade, deadline, at, text = _page(link) if link else ("", "", "", "")
        desc = it.find("description")
        out.append(job(ORG, jid, title, link or FEED, location=address,
                       grade=_grade(grade, title, contract), unit=unit, posted=posted,
                       deadline=deadline, deadline_at=at,
                       description=text or (desc.get_text() if desc is not None else "")))
    return out
