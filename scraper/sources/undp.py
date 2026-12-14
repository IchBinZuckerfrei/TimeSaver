"""UNDP vacancies from its Oracle Recruiting Cloud (Candidate Experience) site CX_1.

jobs.undp.org links every posting to
https://estm.fa.em2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/job/<id>.
The public HCM REST endpoint behind that page lists the requisitions; a per-job
detail call adds grade, bureau and closing date (flexfields).
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from scraper.common import TIMEOUT, instant, job, local_date, session

ORG = "UNDP"
HOST = "https://estm.fa.em2.oraclecloud.com"
TZ = "America/New_York"  # HQ; deadline = calendar date of the closing instant there
SITE = "CX_1"


def _end_date(ts):
    """Oracle gives the closing moment in UTC, e.g. 2026-12-18T04:59:00+00:00
    (= 23:59 New York on the 17th). Shift back 12h to land on the local day."""
    if not ts:
        return ""
    try:
        dt = datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return ts[:10]
    if dt.hour == 0 and dt.minute == 0:
        return dt.strftime("%Y-%m-%d")
    return (dt - timedelta(hours=12)).strftime("%Y-%m-%d")


def oracle_ce(org, host, site, unit_prompts=("Bureau", "Department"), page=25):
    api = host + "/hcmRestApi/resources/latest/"
    reqs, offset, total = [], 0, None
    while total is None or offset < total:
        finder = "findReqs;siteNumber=%s,limit=%d,offset=%d,sortBy=POSTING_DATES_DESC" % (
            site, page, offset)
        r = session.get(api + "recruitingCEJobRequisitions",
                        params={"onlyData": "true", "expand": "requisitionList",
                                "finder": finder}, timeout=TIMEOUT)
        r.raise_for_status()
        item = r.json()["items"][0]
        total = item.get("TotalJobsCount") or 0
        batch = item.get("requisitionList") or []
        if not batch:
            break
        reqs += batch
        offset += len(batch)

    def detail(req_id):
        try:
            r = session.get(api + "recruitingCEJobRequisitionDetails",
                            params={"expand": "all", "onlyData": "true",
                                    "finder": 'ById;Id="%s",siteNumber=%s' % (req_id, site)},
                            timeout=TIMEOUT)
            r.raise_for_status()
            items = r.json().get("items") or []
            return items[0] if items else {}
        except Exception:
            return {}  # keep the listing even if one detail call fails

    with ThreadPoolExecutor(max_workers=4) as pool:
        details = list(pool.map(detail, [q["Id"] for q in reqs]))

    out = []
    for q, d in zip(reqs, details):
        flex = {f.get("Prompt"): (f.get("Value") or "") for f in d.get("requisitionFlexFields") or []}
        grade = flex.get("Grade") or d.get("JobGrade") or ""
        if grade.strip().lower() in ("", "not applicable", "n/a", "na"):
            grade = d.get("RequisitionType") or ""  # e.g. "Consultant"
        unit = ""
        for p in unit_prompts:
            if flex.get(p):
                unit = flex[p]
                break
        unit = unit or d.get("Department") or ""
        # ExternalPostedEndDate is the exact closing instant (e.g. 2026-12-18T04:59:00+00:00)
        at = instant(d.get("ExternalPostedEndDate") or "")
        out.append(job(org, q["Id"], q.get("Title", ""),
                       "%s/hcmUI/CandidateExperience/en/sites/%s/job/%s" % (host, site, q["Id"]),
                       location=q.get("PrimaryLocation") or "",
                       grade=grade, unit=unit,
                       posted=(q.get("PostedDate") or "")[:10],
                       deadline=local_date(at, TZ) or _end_date(d.get("ExternalPostedEndDate")),
                       deadline_at=at,
                       description="\n".join(d.get(k) or "" for k in (
                           "ExternalDescriptionStr", "ExternalResponsibilitiesStr",
                           "ExternalQualificationsStr")).strip()))
    return out


def fetch():
    return oracle_ce(ORG, HOST, SITE)
