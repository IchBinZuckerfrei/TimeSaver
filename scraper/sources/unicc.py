"""UNICC (United Nations International Computing Centre) - WordPress "Simple Job Board" list
on unicc.org/join-us/careers/.

The page is server-rendered with three lists (#Vacancy, #Consultancy, #Internship); each row
gives vacancy notice number, title/link, grade, closing date (dd/mm/yyyy, no time), job type
and duty station. The plugin's WordPress REST endpoint (/wp-json/wp/v2/jobpost) adds each
posting's publication date and full text, matched by link.
"""
import re

from scraper.common import get, iso_date, job, soup, text

ORG = "UNICC"
PAGE = "https://www.unicc.org/join-us/careers/"
REST = "https://www.unicc.org/wp-json/wp/v2/jobpost"
SECTION_GRADE = {"Consultancy": "Consultant", "Internship": "Intern"}


def _rest():
    """link -> (posted, content HTML); {} if the endpoint fails (the list still works)."""
    try:
        posts = get(REST, params={"per_page": 100, "_fields": "date,link,content"}).json()
    except Exception:
        return {}
    return {p.get("link", "").rstrip("/"): ((p.get("date") or "")[:10],
                                            (p.get("content") or {}).get("rendered") or "")
            for p in posts if isinstance(p, dict)}


def _grade(raw, section):
    g = raw.strip()
    m = re.match(r"^([A-Za-z]+)[\s-]*(\d+)$", g)
    if m:
        return "%s-%s" % (m.group(1).upper(), m.group(2))
    if g and g.upper() not in ("NA", "N/A"):
        return g
    return SECTION_GRADE.get(section, "")


def fetch():
    page = soup(get(PAGE).text)
    sections = page.select("div.list-view[id]")
    if not sections:
        raise RuntimeError("UNICC job lists not found")
    extra = _rest()
    out = []
    for sec in sections:
        for row in sec.select("div.sortcolumn"):
            a = row.select_one("a[href] span.job-title")
            a = a.find_parent("a") if a else None
            if not a:
                continue
            url = a["href"]
            notice = text(row.select_one("div.col-md-2"))  # first column
            field = {p.get("data-target-attr"): text(p)
                     for p in row.select("[data-target-attr]") if p.name != "a"}
            posted, content = extra.get(url.rstrip("/"), ("", ""))
            out.append(job(ORG, notice or url, text(a), url,
                           location=field.get("station", ""),
                           grade=_grade(field.get("grade", ""), sec["id"]),
                           posted=posted,
                           deadline=iso_date(field.get("date", ""), dayfirst=True),
                           description=content))
    return out
