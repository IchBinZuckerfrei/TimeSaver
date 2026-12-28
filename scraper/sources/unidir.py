"""UNIDIR (UN Institute for Disarmament Research) - "Current opportunities" on
unidir.org/work-with-us (WordPress, server-rendered).

Each list item gives title/link, type (e.g. "General"), duty station and closing date (date
only). The WordPress REST endpoint for the "job" post type adds the publication date. Posting
pages (/job/<slug>/) are server-rendered, so the default page_describe reads them.
Postings UNIDIR advertises on careers.un.org (department "United Nations Institute for Disarmament
Research") are added too (the user asked for UNIDIR's postings, 2026-12-27); one also listed on
unidir.org, whose slug ends in the careers.un.org job id, is kept once (the unidir.org entry).
"""
from scraper.common import get, iso_date, job, page_describe, soup, text, un_careers_jobs, un_describe

ORG = "UNIDIR"
PAGE = "https://unidir.org/work-with-us"
REST = "https://unidir.org/wp-json/wp/v2/job"
TYPE_GRADE = {"internship": "Intern", "consultancy": "Consultant", "consultant": "Consultant"}


def _posted():
    """link -> publication date; {} if the endpoint fails."""
    try:
        posts = get(REST, params={"per_page": 100, "_fields": "date,link"}).json()
    except Exception:
        return {}
    return {p.get("link", "").rstrip("/"): (p.get("date") or "")[:10]
            for p in posts if isinstance(p, dict)}


def fetch():
    page = soup(get(PAGE).text)
    if not page.find(string=lambda s: s and "Current opportunities" in s):
        raise RuntimeError("UNIDIR opportunities section not found")
    posted = _posted()
    out = []
    for li in page.select("li.job-table__item"):
        a = li.select_one("a[href]")
        if not a:
            continue
        url = a["href"]
        kind = text(li.select_one(".job-table__item-type"))
        closing = text(li.select_one(".job-table__item-date")).replace("Closing date", "")
        out.append(job(ORG, url.rstrip("/").rsplit("/", 1)[-1],
                       text(li.select_one(".job-table__item-title")) or text(a), url,
                       location=text(li.select_one(".job-table__item-location")),
                       grade=TYPE_GRADE.get(kind.lower(), ""),
                       unit="" if kind.lower() == "general" else kind,
                       posted=posted.get(url.rstrip("/"), ""),
                       deadline=iso_date(closing)))
    ids = {j["id"].rsplit("-", 1)[-1] for j in out}
    out += [j for j in un_careers_jobs(ORG, lambda o: o == ORG) if j["id"].split(":")[-1] not in ids]
    return out


def describe(j):
    return un_describe(j) if "careers.un.org" in j["url"] else page_describe(j)
