"""Caribbean Development Bank - Drupal page caribank.org/work-with-us/careers/open-positions
(one article.node--type-jobs per vacancy, all on one page).

Fields: title (h4), "Application Deadline" (<time datetime="2027-01-07T23:59:59Z">, shown as
"Thursday, January 7, 2027 - 23:59"), a teaser, and a "View Job Description" link to the
SAP SuccessFactors requisition page career5.successfactors.eu/sfcareer/jobreqcareer?jobId=N
&company=caribbeandP2; jobId is the id and that page the job URL. No location or posted date.

Closing time: the "Z" in the datetime attribute is wrong: the time is Barbados time (the job
descriptions say "11:59 pm AST", UTC-4), so the wall-clock date and time are read from the
attribute and deadline_at is that time in America/Barbados.

Descriptions: the requisition page keeps its text inside a <form>, which page_describe drops,
so describe() returns its .joqReqDescription block.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import get, job, local_instant

ORG = "CDB"
BASE = "https://www.caribank.org"
PAGE = BASE + "/work-with-us/careers/open-positions"
TZ = "America/Barbados"


def fetch():
    s = BeautifulSoup(get(PAGE).text, "lxml")
    out, seen = [], set()
    for art in s.select("article.node--type-jobs"):
        h = art.find(["h2", "h3", "h4"])
        title = h.get_text(" ", strip=True) if h else ""
        jd = art.find("a", href=re.compile(r"jobreqcareer\?"))
        m = re.search(r"jobId=(\d+)", jd["href"]) if jd else None
        if m:
            jid, url = m.group(1), jd["href"]
        else:  # no requisition link: fall back to the node
            jid = "n" + (art.get("data-history-node-id") or title)
            url = BASE + art.get("about", "/work-with-us/careers/open-positions")
        if not title or jid in seen:
            continue
        seen.add(jid)
        deadline = deadline_at = ""
        t = art.select_one(".field--node--field-application-deadline time[datetime]") \
            or art.find("time", datetime=True)
        dm = re.match(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})", t["datetime"]) if t else None
        if dm:
            deadline = dm.group(1)
            # wall-clock Barbados time despite the "Z"; date-only values carry no real time
            if dm.group(2) not in ("00:00", "12:00"):
                deadline_at = local_instant(deadline, dm.group(2), TZ)
        out.append(job(ORG, jid, title, url, deadline=deadline, deadline_at=deadline_at))
    return out


def describe(job):
    s = BeautifulSoup(get(job["url"]).text, "lxml")
    el = s.select_one(".joqReqDescription")
    if el is None:
        raise ValueError("no job description block on the requisition page")
    return str(el)
