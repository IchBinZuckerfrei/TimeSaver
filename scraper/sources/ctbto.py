"""CTBTO (Preparatory Commission for the Comprehensive Nuclear-Test-Ban Treaty Organization)
- classic SAP SuccessFactors career site (jobs.ctbto.org redirects to
career2.successfactors.eu/career?company=ctbtoprepa).

The site's public XML job feed lists every open posting with its full description (HTML):
<Job> with JobTitle, ReqId, Posted-Date (dd/mm/yyyy), filter4 ("Type of Employment...") and
Job-Description. The description's header table holds "Deadline for Applications" (a date,
no time); its Grade/Division fields are unfilled template placeholders ("[[jobGrade]]"), so
the grade is read from the title ("Web Administrator (P-3)"). All posts are at the Vienna
headquarters.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import get, iso_date, job

ORG = "CTBTO"
BASE = "https://career2.successfactors.eu/career"
FEED = BASE + "?company=ctbtoprepa&career_ns=job_listing_summary&resultType=XML"
JOB_URL = (BASE + "?company=ctbtoprepa&career_ns=job_listing&career_job_req_id=%s"
           "&navBarLevel=JOB_SEARCH")


def _text(el):
    return el.get_text(" ", strip=True) if el is not None else ""


def _grade(title, kind):
    m = re.search(r"\((ASG|[PDG])[-\s]?(\d)\)", title)
    if m:
        return m.group(1) if m.group(1) == "ASG" else "%s-%s" % (m.group(1), m.group(2))
    low = (title + " " + kind).lower()
    if "intern" in low:
        return "Intern"
    if "consult" in low:
        return "Consultant"
    return kind


def fetch():
    r = get(FEED)
    if b"<Job-Listing" not in r.content[:500]:
        raise RuntimeError("CTBTO feed is not the XML job listing")
    feed = BeautifulSoup(r.content, "xml")
    out = []
    for j in feed.find_all("Job"):
        rid = _text(j.find("ReqId"))
        title = _text(j.find("JobTitle"))
        if not rid or not title:
            continue
        desc = j.find("Job-Description")
        html = desc.get_text() if desc is not None else ""
        body = BeautifulSoup(html, "lxml").get_text(" ", strip=True)
        m = re.search(r"Deadline for Applications\s*:?\s*(\d{1,2})\s*([A-Za-z]+)\s+(\d{4})", body)
        deadline = iso_date("%s %s %s" % m.groups()) if m else ""
        kind = re.sub(r"^Type of Employment\s*", "", _text(j.find("filter4")))
        out.append(job(ORG, rid, title, JOB_URL % rid, location="Vienna, Austria",
                       grade=_grade(title, kind),
                       posted=iso_date(_text(j.find("Posted-Date")), dayfirst=True),
                       deadline=deadline, description=html))
    return out
