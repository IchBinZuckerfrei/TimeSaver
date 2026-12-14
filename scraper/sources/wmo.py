"""WMO e-recruitment -- Oracle Recruiting Cloud (HCM REST), site CX_5001.

The Oracle tenant estm.fa.em2 is shared with other UN entities (UNDP = CX_1,
ICAO = CX_3001, ...); CX_5001 is the WMO career site linked from wmo.int/jobs.
The list endpoint has no deadline/grade, so each requisition's detail record
is fetched as well.
"""
import re
from datetime import datetime, timedelta

from scraper.common import TIMEOUT, instant, job, local_date, session

ORG = "WMO"
HOST = "https://estm.fa.em2.oraclecloud.com"
SITE = "CX_5001"
PAGE = 25
TZ = "Europe/Zurich"  # Geneva HQ (tzdb has no "Europe/Geneva"; Zurich is its zone)


def _oracle_list(host, site):
    url = host + "/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
    out, offset, total = [], 0, None
    while total is None or offset < total:
        params = ("onlyData=true&expand=requisitionList.secondaryLocations"
                  "&finder=findReqs;siteNumber={},limit={},offset={},sortBy=POSTING_DATES_DESC"
                  .format(site, PAGE, offset))
        r = session.get(url + "?" + params, timeout=TIMEOUT)
        r.raise_for_status()
        item = (r.json().get("items") or [{}])[0]
        if total is None:
            total = item.get("TotalJobsCount") or 0
        reqs = item.get("requisitionList") or []
        if not reqs:
            break
        out += reqs
        offset += len(reqs)
    return out


def _oracle_detail(host, site, rid):
    url = (host + "/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails"
           "?expand=all&onlyData=true&finder=ById;Id=%22{}%22,siteNumber={}".format(rid, site))
    r = session.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    items = r.json().get("items") or []
    return items[0] if items else {}


def _geneva_date(ts):
    """'2027-01-06T22:59:00+00:00' -> local (CET, UTC+1) calendar date."""
    if not ts:
        return ""
    try:
        dt = datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return ts[:10]
    return (dt + timedelta(hours=1)).strftime("%Y-%m-%d")


def _grade(title, flex, rtype):
    g = flex.get("Grade", "")
    if g and g.lower() not in ("not applicable", "n/a"):
        m = re.match(r"^([A-Z]+)[.\s-]*(\d+)$", g.upper())
        return f"{m.group(1)}-{m.group(2)}" if m else g
    m = re.search(r"\b(P|D|G|NO|GS)[.\s-]?(\d)\b", title)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    kind = (flex.get("Vacancy Type", "") + " " + (rtype or "") + " " + title).lower()
    if "consult" in kind or "ssa" in kind:
        return "Consultant"
    if "intern" in kind:
        return "Intern"
    return flex.get("Vacancy Type", "") or rtype or ""


def fetch():
    out = []
    for req in _oracle_list(HOST, SITE):
        rid = req["Id"]
        try:
            d = _oracle_detail(HOST, SITE, rid)
        except Exception:
            d = {}
        flex = {f.get("Prompt"): f.get("Value") or "" for f in d.get("requisitionFlexFields") or []}
        title = req.get("Title") or d.get("Title") or ""
        locs = [req.get("PrimaryLocation") or ""] + [
            s.get("Name", "") for s in req.get("secondaryLocations") or []]
        end = d.get("ExternalPostedEndDate") or req.get("PostingEndDate") or ""
        at = instant(end)  # exact closing instant, e.g. 2027-01-06T22:59:00+00:00
        out.append(job(
            ORG, rid, title,
            f"{HOST}/hcmUI/CandidateExperience/en/sites/{SITE}/job/{rid}",
            location="; ".join(x for x in locs if x),
            grade=_grade(title, flex, d.get("RequisitionType")),
            unit=d.get("Department") or req.get("Department") or "",
            posted=req.get("PostedDate") or (d.get("ExternalPostedStartDate") or "")[:10],
            deadline=local_date(at, TZ) or _geneva_date(end), deadline_at=at,
            description="\n".join(d.get(k) or "" for k in (
                "ExternalDescriptionStr", "ExternalResponsibilitiesStr",
                "ExternalQualificationsStr")).strip()))
    return out
