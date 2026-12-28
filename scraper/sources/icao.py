"""ICAO vacancies: Oracle Recruiting Cloud (Candidate Experience) site CX_3001 on the
estm.fa.em2 tenant shared with UNDP, UN Women, UNFPA and WMO, plus ICAO's senior (D-level)
and some P posts, which are advertised on careers.un.org instead (no overlap between the two).

The Oracle list has no grade or closing date, so each requisition's detail record is read
as well: flexfield "Grade" (P5, G6, CS = consultant, IN = intern), "ICAO Practice Area", and
ExternalPostedEndDate, the exact closing instant (04:59 UTC = 23:59 Montreal time).
The ~95 standing "ICAO Roster-..." expert rosters (technical cooperation, open all year)
are kept, marked "standing" (the user's rule of 2026-12-27: run.standing_deadline).

Careful: an unknown siteNumber on this tenant returns every site's jobs, so SITE must be right.
"""
import re
from concurrent.futures import ThreadPoolExecutor

from scraper.common import (TIMEOUT, instant, job, local_date, session, un_careers_jobs,
                            un_describe)

ORG = "ICAO"
HOST = "https://estm.fa.em2.oraclecloud.com"
SITE = "CX_3001"
API = HOST + "/hcmRestApi/resources/latest/"
TZ = "America/Toronto"  # Montreal HQ
ROSTER = re.compile(r"^\s*ICAO Roster\b", re.I)
SPECIAL_GRADES = {"CS": "Consultant", "IN": "Intern"}
DESC_KEYS = ("ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")


def _list():
    out, offset, total = [], 0, None
    while total is None or offset < total:
        r = session.get(API + "recruitingCEJobRequisitions", params={
            "onlyData": "true", "expand": "requisitionList.secondaryLocations",
            "finder": "findReqs;siteNumber=%s,limit=25,offset=%d,sortBy=POSTING_DATES_DESC"
                      % (SITE, offset)}, timeout=TIMEOUT)
        r.raise_for_status()
        item = (r.json().get("items") or [{}])[0]
        total = item.get("TotalJobsCount") or 0
        batch = item.get("requisitionList") or []
        if not batch:
            break
        out += batch
        offset += len(batch)
    return out


def _detail(rid):
    r = session.get(API + "recruitingCEJobRequisitionDetails", params={
        "expand": "all", "onlyData": "true",
        "finder": 'ById;Id="%s",siteNumber=%s' % (rid, SITE)}, timeout=TIMEOUT)
    r.raise_for_status()
    return (r.json().get("items") or [{}])[0]


def _safe_detail(rid):
    try:
        return _detail(rid)
    except Exception:
        return {}  # keep the listing even if one detail call fails


def _grade(flex, rtype):
    g = (flex.get("Grade") or "").strip()
    if g.upper() in SPECIAL_GRADES:
        return SPECIAL_GRADES[g.upper()]
    m = re.match(r"^([A-Za-z]+)[.\s-]*(\d+)$", g)
    if m:
        return "%s-%s" % (m.group(1).upper(), m.group(2))
    if g and g.lower() not in ("not applicable", "n/a", "na"):
        return g
    low = (rtype or "").lower()
    return "Consultant" if "consult" in low else "Intern" if "intern" in low else rtype or ""


def _unit(title, flex):
    if flex.get("ICAO Practice Area"):
        return flex["ICAO Practice Area"]
    # bureau/section code at the end of the title: "Finance Associate, FIN", "(IMS/ADB)"
    m = re.search(r"(?:,\s*|\()([A-Z]{2,5}(?:/[A-Z]{2,5})?)\)?\s*$", title)
    return m.group(1) if m else ""


def _description(d):
    return "\n".join(d.get(k) or "" for k in DESC_KEYS).strip()


def describe(job):
    """careers.un.org postings: the full opening text; Oracle postings: the detail record."""
    if "careers.un.org" in job["url"]:
        return un_describe(job)
    return _description(_detail(job["id"].split(":")[-1]))


def fetch():
    reqs = _list()
    with ThreadPoolExecutor(max_workers=4) as pool:
        details = list(pool.map(_safe_detail, [q["Id"] for q in reqs]))
    out = []
    for q, d in zip(reqs, details):
        rid = str(q["Id"])
        flex = {f.get("Prompt"): (f.get("Value") or "")
                for f in d.get("requisitionFlexFields") or []}
        title = q.get("Title") or d.get("Title") or ""
        locs = [q.get("PrimaryLocation") or ""] + [
            s.get("Name", "") for s in q.get("secondaryLocations") or []]
        at = instant(d.get("ExternalPostedEndDate") or "")
        out.append(job(ORG, rid, title,
                       "%s/hcmUI/CandidateExperience/en/sites/%s/job/%s" % (HOST, SITE, rid),
                       location="; ".join(x for x in locs if x),
                       grade=_grade(flex, d.get("RequisitionType")),
                       unit=_unit(title, flex),
                       posted=(q.get("PostedDate") or "")[:10],
                       deadline=local_date(at, TZ) if at else "",
                       deadline_at=at,
                       description=_description(d)))
        if ROSTER.match(title):
            out[-1]["standing"] = True  # kept (the user's rule): run.standing_deadline
    return out + un_careers_jobs(ORG, lambda o: o == ORG)
