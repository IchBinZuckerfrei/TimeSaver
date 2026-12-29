"""IFAD vacancies from its PeopleSoft Candidate Gateway ("Careers Centre").

www.ifad.org (careers pages) sits behind a Cloudflare challenge, but the Careers
Centre at https://job.ifad.org (PeopleSoft HCM, fluid UI) is public. Its job search
page renders every open posting server-side as a grid with ID, title, location,
department and posted date. A cookie-less request to a posting deep link renders
the variant of that grid that also has the Close Date column, so we use that.
Rows include IFAD's standing rosters ("Register as a Consultant", internship
programme), which the site lists alongside vacancies.

Since 2026-12 job.ifad.org answers scripts with a Cloudflare challenge (403) as well. IFAD publishes
no vacancy feed (checked 2026-12-27: no RSS, not on careers.un.org or ReliefWeb), so while the
challenge lasts fetch() reads UNjobnet's repost of IFAD's openings instead (scraper/unjobnet.py, the
user's wish of 2026-12-28; ids "IFAD:unj…", links to UNjobnet).
"""
import re

import requests
from bs4 import BeautifulSoup

from scraper import unjobnet
from scraper.common import TIMEOUT, iso_date, job, session

ORG = "IFAD"
BASE = "https://job.ifad.org/psc/IFHRPRDE/CAREERS/JOBS/c/HRS_HRAM_FL.HRS_CG_SEARCH_FL.GBL"
SEARCH = BASE + "?Page=HRS_APP_SCHJOB_FL&Action=U&FOCUS=Applicant&SiteId=1"
POSTING = BASE + "?Page=HRS_APP_JBPST_FL&Action=U&FOCUS=Applicant&SiteId=1&JobOpeningId=%s&PostingSeq=1"


def _rows(html):
    soup = BeautifulSoup(html, "lxml")

    def val(field, i):
        el = soup.find(id="%s$%d" % (field, i))
        return el.get_text(" ", strip=True) if el else ""

    rows, i = [], 0
    while soup.find(id="HRS_APP_JBSCH_I_HRS_JOB_OPENING_ID$%d" % i):
        rows.append({
            "id": val("HRS_APP_JBSCH_I_HRS_JOB_OPENING_ID", i),
            "title": val("SCH_JOB_TITLE", i),
            "location": val("LOCATION", i),
            "unit": val("HRS_APP_JBSCH_I_HRS_DEPT_DESCR", i),
            "posted": iso_date(val("SCH_OPENED", i)),          # MM/DD/YYYY
            "deadline": iso_date(val("HRS_JO_PST_CLS_DT", i)),
        })
        i += 1
    m = re.search(r"(\d+)\s+jobs? found", soup.get_text(" "))
    return rows, (int(m.group(1)) if m else None)


def _get(url):
    # PeopleSoft keeps per-session page state in cookies; the grid variant with
    # the Close Date column is only rendered on a session's first request, so
    # use a fresh cookie jar (same polite headers as the shared session).
    s = requests.Session()
    s.headers.update(session.headers)
    r = s.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    return r.text


ROSTER = re.compile(r"(?i)^(register as|apply to the internship)")  # standing calls on the list


def fetch():
    try:
        return _careers_centre()
    except Exception as err:  # job.ifad.org's bot challenge: UNjobnet's repost instead
        print(f"IFAD: Careers Centre unavailable ({type(err).__name__}: {err}); reading UNjobnet")
        return unjobnet.fetch(ORG, "IFAD", "Europe/Rome", standing=ROSTER)


def _careers_centre():
    # A posting deep link with an unknown id falls back to the full results grid
    # (with Close Date); the plain search page is the fallback (no Close Date).
    rows, total = _rows(_get(POSTING % "0"))
    if not rows:
        rows, total = _rows(_get(SEARCH))
    if not rows:
        raise RuntimeError("IFAD Careers Centre returned no job grid")
    if total is not None and total > len(rows):
        raise RuntimeError("IFAD: page says %d jobs but only %d rows parsed" % (total, len(rows)))
    out = [job(ORG, x["id"], x["title"], POSTING % x["id"],
               location=x["location"].title() if x["location"].isupper() else x["location"],
               unit=x["unit"], posted=x["posted"], deadline=x["deadline"])
           for x in rows]
    for j in out:
        if ROSTER.search(j["title"]):
            j["standing"] = True
    return out
