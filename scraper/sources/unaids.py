"""UNAIDS Secretariat - XML feeds of its e-recruitment system (erecruit.unaids.org), the same
feeds that unaids.org/en/vacanciesandtenders/vacancies loads in the browser: professional,
general service and internship vacancies.

Each <JobPositionInformation> has JobPositionPostingId, JobPositionPostNumber, JobPositionURL
(relative to /public/), JobPositionTitle, JobPositionGrade, JobPositionUnit, JobPositionDutyStation,
JobPositionContractType and JobPositionClosingDate (YYYYMMDD, no time). The feeds are often
empty (no open vacancies). Posting pages are server-rendered (default page_describe).
Consultancies are advertised separately (emailed ToRs), not in these feeds.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper.common import get, iso_date, job

ORG = "UNAIDS"
FEEDS = {"ppub": "", "gpub": "", "iship": "Intern"}  # feed -> default grade
FEED_URL = "https://erecruit.unaids.org/xml/xml_unaids_%s.asp"
BASE = "https://erecruit.unaids.org/public/"
DATES = ("%Y%m%d", "%d/%m/%Y", "%d %b %Y", "%d %B %Y", "%Y-%m-%d")


def _field(el, name):
    f = el.find(name)
    if f is None:
        return ""
    # some values contain markup, e.g. JobPositionUnit "/AI<br/>AI UNAIDS Joint ..."
    parts = [p.strip() for p in f.get_text("\n").splitlines() if p.strip()]
    return parts[-1] if parts else ""


def _grade(raw, default):
    if default:
        return default
    m = re.match(r"^\s*([A-Za-z]+)[\s.-]*(\d+)\s*$", raw or "")
    if m:
        return "%s-%s" % (m.group(1).upper(), m.group(2))
    return raw or ""


def fetch():
    out, seen = [], set()
    for feed, default in FEEDS.items():
        r = get(FEED_URL % feed)
        if b"<root" not in r.content[:300]:
            raise RuntimeError("UNAIDS feed %s is not the expected XML" % feed)
        for info in BeautifulSoup(r.content, "xml").find_all("JobPositionInformation"):
            title = _field(info, "JobPositionTitle")
            href = _field(info, "JobPositionURL")
            jid = _field(info, "JobPositionPostingId") or _field(info, "JobPositionPostNumber")
            if not title or not (jid or href) or (jid or href) in seen:
                continue
            seen.add(jid or href)
            out.append(job(ORG, jid or href, title, urljoin(BASE, href) if href else BASE,
                           location=_field(info, "JobPositionDutyStation"),
                           grade=_grade(_field(info, "JobPositionGrade"), default),
                           unit=_field(info, "JobPositionUnit"),
                           deadline=iso_date(_field(info, "JobPositionClosingDate"),
                                             formats=DATES)))
    return out
