"""An organization's open postings as UNjobnet (www.unjobnet.org) reposts them, for organizations whose own
career sites answer scripts with a bot challenge: IFAD and UNFCCC fall back to it, AfDB reads only it (the
user's wish of 2026-12-28 to try another way). UNjobnet's robots.txt allows crawlers outside /jd/,
/salaryscale/ and /go/ (checked 2026-12-28). Its /organizations/<slug>/jobs page lists every open posting
of the organization, 9 a page (?page=N); each posting page carries schema.org JobPosting JSON-LD (title, posted date, closing
instant, duty station, the full description) and the grade as a pill. Links go to UNjobnet's posting page,
whose Apply button leads to the organization's own.
"""
import json
import re
import time

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, instant, job, local_date, session

BASE = "https://www.unjobnet.org"
PAUSE = 1.0  # seconds between posting pages


def _posting(org: str, url: str, html: str, tz: str, standing) -> dict:
    soup = BeautifulSoup(html, "lxml")
    ld = {}
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            d = json.loads(s.string or "")
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("@type") == "JobPosting":
            ld = d
            break
    if not ld:  # standing calls (rosters) come without it: the page's own title and description
        h1, body = soup.select_one("h1"), soup.select_one("div#jd")
        if not h1 or not body:
            raise RuntimeError(f"UNjobnet: no posting data on {url}")
        ld = {"title": h1.get_text(" ", strip=True), "description": str(body)}
    pill = soup.find(lambda t: t.name in ("a", "span") and "jd-pill" in (t.get("class") or [])
                     and t.find("i", class_="bi-layers"))
    unit = soup.select_one("div.mb-2.text-muted")
    place = soup.select_one("div.jd-location")
    location = " ".join(place.get_text(" ", strip=True).split()) if place else ""
    # "Rome (Italy)" -> "Rome, Italy"; "Bonn ( Germany ) Pakistan" -> "Bonn, Germany; Pakistan"
    location = re.sub(r"\s*\(\s*([^()]+?)\s*\)\s*", r", \1; ", location).strip("; ")
    grade = pill.get_text(" ", strip=True) if pill else ""
    grade = "" if grade.upper() in ("N/A", "NA") else grade
    at = instant(ld.get("validThrough") or "")
    ident = (ld.get("identifier") or {}).get("value") or re.search(r"-(\d+)$", url).group(1)
    j = job(org, "unj" + str(ident), ld.get("title") or "", url, location=location,
            grade=grade,
            unit=unit.get_text(" ", strip=True) if unit else "",
            posted=(ld.get("datePosted") or "")[:10], deadline=local_date(at, tz) if at else "",
            deadline_at=at, description=ld.get("description") or "")
    if standing and standing.search(j["title"]):
        j["standing"] = True
    return j


def _links(slug: str) -> list:
    """Posting links of /organizations/<slug>/jobs, which lists 9 a page (?page=2, ...)."""
    links, page, total = [], 1, None
    while True:
        r = session.get(f"{BASE}/organizations/{slug}/jobs", params={"page": page}, timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        if total is None:
            m = re.search(r"(\d+) open positions? at", soup.get_text(" "))
            if m is None:
                raise RuntimeError(f"UNjobnet: no job count on the {slug} page")
            total = int(m.group(1))
        before = len(links)
        for a in soup.find_all("a", href=True):
            if re.match(r"/jobs/detail/[\w-]*-\d+$", a["href"]) and a["href"] not in links:
                links.append(a["href"])
        if len(links) >= total or len(links) == before or page >= 50:
            break
        page += 1
        time.sleep(PAUSE)
    if len(links) != total:
        raise RuntimeError(f"UNjobnet: {slug} page says {total} open positions, {len(links)} parsed")
    return links


def fetch(org: str, slug: str, tz: str, standing=None) -> list:
    """slug: the organization's name in UNjobnet's URLs (e.g. "IFAD"); tz: the zone of its closing dates;
    standing: a regex for titles that are standing calls (rosters) rather than vacancies."""
    links = _links(slug)
    out = []
    for href in links:
        time.sleep(PAUSE)
        p = session.get(BASE + href, timeout=TIMEOUT)
        p.raise_for_status()
        out.append(_posting(org, BASE + href, p.text, tz, standing))
    return out
