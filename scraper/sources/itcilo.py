"""ITCILO (International Training Centre of the ILO, Turin) - jobs.itcilo.org, a small
server-rendered site.

The home page has a "Vacancy Available" and an "Internship available" section; each holds a
table (Vacancy Title -> view_vacancy/<n>, Vacancy N°, Closing Date "April 10, 2026", Job family)
or a "There are no ... available at the moment" note. Each posting page (a handful at most) is
read once for its "General Information" block (Grade "P 2", Contract Type, Organization unit,
Duty Station) and description. Closing dates have no stated time.
"""
import re
from urllib.parse import urljoin

from scraper.common import get, html_text, iso_date, job, soup, text

ORG = "ITCILO"
BASE = "https://jobs.itcilo.org/"


def _after(lines, label):
    for i, line in enumerate(lines[:-1]):
        if line.strip().rstrip(":").lower() == label.lower():
            return lines[i + 1].strip()
    return ""


def _page(url):
    """(fields, description text); ({}, "") if the page can't be read."""
    try:
        page = soup(get(url).text)
    except Exception:
        return {}, ""
    main = page.select_one(".main-content") or page
    lines = html_text(str(main)).splitlines()
    fields = {k: _after(lines, k) for k in ("Number", "Grade", "Contract Type",
                                            "Application Deadline", "Organization unit",
                                            "Duty Station")}
    return fields, "\n".join(lines)


def _grade(raw, intern):
    if intern:
        return "Intern"
    m = re.match(r"^([A-Za-z]+)[\s.-]*(\d+)$", raw or "")
    return "%s-%s" % (m.group(1).upper(), m.group(2)) if m else raw or ""


def fetch():
    page = soup(get(BASE).text)
    heads = page.select("h2")
    if not any("vacanc" in text(h).lower() for h in heads):
        raise RuntimeError("ITCILO vacancy sections not found")
    out, seen = [], set()
    for table in page.select("table"):
        head = table.find_previous("h2")
        intern = "intern" in text(head).lower()
        labels = [text(th).lower() for th in table.select("th")]
        for tr in table.select("tbody tr"):
            a = tr.select_one('a[href*="view_vacancy"]')
            if not a:
                continue
            url = urljoin(BASE, a["href"])
            m = re.search(r"view_vacancy/(\d+)", url)
            jid = m.group(1) if m else url
            if jid in seen:
                continue
            seen.add(jid)
            cells = dict(zip(labels, (text(td) for td in tr.select("td"))))
            f, desc = _page(url)
            deadline = iso_date(cells.get("closing date") or f.get("Application Deadline", ""))
            out.append(job(ORG, jid, text(a), url,
                           location=f.get("Duty Station") or "Turin, Italy",
                           grade=_grade(f.get("Grade", ""), intern),
                           unit=f.get("Organization unit") or cells.get("job family", ""),
                           deadline=deadline, description=desc))
    return out
