"""OPEC Fund for International Development - vacancies page on opecfund.org (server-rendered;
each div.list-item has the vacancy number in <p> and the title link /vacancies/<slug>).
Applications go through a SuccessFactors portal that has no public list.

Each vacancy page is read (one request per job; usually a few): a block of
<p><strong>Label:</strong> value</p> lines gives Department/Unit, "Date of Issuance",
"Deadline of Applications" ("January 3, 2027"), Grade ("H2") and Contract Type; the page's
content area is passed on as the description.

Closing time: none is stated, so deadline_at stays empty.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import TIMEOUT, get, iso_date, job, pmap, session

ORG = "OPEC Fund"
BASE = "https://opecfund.org"
PAGE = BASE + "/work-with-us/career-opportunities/vacancies"


def _page(url):
    """{label: value} from the vacancy page + its description HTML; {} on failure."""
    try:
        r = session.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception:
        return {}  # the page is optional
    s = BeautifulSoup(r.text, "lxml")
    area = s.select_one(".content-area") or s.select_one("main")
    if area is None:
        return {}
    out = {"description": str(area)}
    for p in area.find_all("p"):
        strong = p.find("strong")
        if strong is None:
            continue
        label = strong.get_text(" ", strip=True).rstrip(": ").lower()
        value = " ".join(p.get_text(" ").replace("\xa0", " ").split())
        value = value[len(" ".join(strong.get_text(" ").split())):].strip(" :")
        if label and value:
            out.setdefault(label, value)
    return out


def fetch():
    s = BeautifulSoup(get(PAGE).text, "lxml")
    jobs, seen = [], set()
    for item in s.select("div.list-item"):
        a = item.find("a", href=re.compile(r"/vacancies/[^/?#]+$"))
        if a is None:
            continue
        ref = item.find("p")
        ref = ref.get_text(strip=True) if ref else ""
        jid = ref if ref.isdigit() else a["href"].rstrip("/").split("/")[-1]
        if jid in seen:
            continue
        seen.add(jid)
        url = a["href"] if a["href"].startswith("http") else BASE + a["href"]
        jobs.append(job(ORG, jid, a.get_text(" ", strip=True), url))
    for j, page in zip(jobs, pmap(_page, [j["url"] for j in jobs], workers=4)):
        j["unit"] = page.get("department/unit") or page.get("department") or ""
        j["grade"] = page.get("grade", "")
        j["posted"] = iso_date(page.get("date of issuance", ""))
        j["deadline"] = iso_date(page.get("deadline of applications", ""))
        if page.get("description"):
            j["description"] = page["description"]
    return jobs
