"""IUCN - iRESY e-recruitment, server-rendered list
(hrms.iucn.org/iresy/index.cfm?event=vac.showOpenList).

One table row per vacancy: "#7777" (vacancy number), then title / unit / organisation,
office / city / country (plus free-text notes), and the closing date ("30 December 2026",
no time). The same system also recruits for organisations IUCN hosts (Ramsar Convention
secretariat, TRAFFIC): for those the unit is the organisation line. Grade, contract type and
the full text are on the posting page (event=vac.show&vacId=N), read by page_describe.
Consultancies under "CONSULTANCIES" link only to a PDF terms of reference; they are kept with
that URL and no description."""
import re

from scraper.common import get, iso_date, job, page_describe, pdf_text, soup

ORG = "IUCN"
BASE = "https://hrms.iucn.org"
LIST = BASE + "/iresy/index.cfm?event=vac.showOpenList"


def _lines(td):
    """A cell's <br>-separated lines (empty strings mark blank lines)."""
    out, cur = [], []
    for el in td.children:
        if getattr(el, "name", None) == "br":
            out.append(" ".join(" ".join(cur).split()))
            cur = []
        else:
            cur.append(el.get_text(" ") if hasattr(el, "get_text") else str(el))
    out.append(" ".join(" ".join(cur).split()))
    return out


def fetch():
    s = soup(get(LIST).text)
    out = []
    for tr in s.select("tr"):
        a = tr.select_one('a[href*="event=vac.show&"], a[href*="offline_vacancy_id="]')
        tds = tr.find_all("td", recursive=False)
        if not a or len(tds) < 4:
            continue
        href = a["href"] if a["href"].startswith("http") else BASE + a["href"]
        what = [x for x in _lines(tds[1]) if x]
        where = _lines(tds[2])
        title = " ".join(a.get_text(" ").split()) or (what[0] if what else "")
        unit_line = what[1] if len(what) > 1 else ""
        org_line = what[2] if len(what) > 2 else ""
        unit = unit_line if not org_line or "(IUCN)" in org_line else org_line
        deadline = iso_date(" ".join(tds[3].get_text(" ").split()))
        m = re.search(r"vacId=(\d+)", href)
        if m:  # vacancy: office / city / country / '' / notes
            vid = re.sub(r"\D", "", tds[0].get_text()) or m.group(1)
            loc = ", ".join(x for x in where[1:3] if x) or where[0]
            out.append(job(ORG, vid, title, href, location=loc, unit=unit, deadline=deadline))
        else:  # consultancy: only a PDF; office+city / country
            cid = re.search(r"offline_vacancy_id=(\d+)", href).group(1)
            loc = ", ".join(x for x in where[:2] if x)
            out.append(job(ORG, "c" + cid, title, href, location=loc, unit=unit,
                           grade="Consultant", deadline=deadline))
    return out


def describe(job):
    """Posting page text; a consultancy's link is its terms of reference (PDF)."""
    if "offline_vacancy_id=" in job["url"]:
        return pdf_text(job["url"])
    return page_describe(job)
