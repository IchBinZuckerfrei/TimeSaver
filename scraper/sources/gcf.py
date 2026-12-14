"""Green Climate Fund.

Staff/intern vacancies: Oracle Recruiting Cloud (jobs.greenclimate.fund ->
iaayou.fa.ocs.oraclecloud.com, site CX_1001). The public candidate-experience REST
list gives title/location/posted; per-requisition details add grade, department and
closing date (~1 request per posting).

Consultancies: separate SAP SuccessFactors career site (jobs.consultant.greenclimate.fund),
parsed from its public search results HTML.
"""
import re

from bs4 import BeautifulSoup

from scraper.common import session, job, iso_date, TIMEOUT

ORG = "GCF"
ORC = "https://iaayou.fa.ocs.oraclecloud.com/hcmRestApi/resources/latest/"
SITE = "CX_1001"
CONSULT = "https://jobs.consultant.greenclimate.fund"


def _orc_jobs():
    reqs, offset, total = [], 0, None
    while total is None or offset < total:
        r = session.get(ORC + "recruitingCEJobRequisitions", params={
            "onlyData": "true", "expand": "requisitionList.secondaryLocations",
            "finder": "findReqs;siteNumber=%s,limit=25,offset=%d,sortBy=POSTING_DATES_DESC"
                      % (SITE, offset)}, timeout=TIMEOUT)
        r.raise_for_status()
        item = (r.json().get("items") or [{}])[0]
        total = item.get("TotalJobsCount") or 0
        batch = item.get("requisitionList") or []
        if not batch:
            break
        reqs += batch
        offset += len(batch)

    out = []
    for q in reqs:
        rid = str(q["Id"])
        grade = unit = deadline = ""
        try:
            d = session.get(ORC + "recruitingCEJobRequisitionDetails", params={
                "onlyData": "true",
                "finder": 'ById;Id="%s",siteNumber=%s' % (rid, SITE)}, timeout=TIMEOUT)
            d.raise_for_status()
            det = (d.json().get("items") or [{}])[0]
            grade = det.get("JobGrade") or det.get("RequisitionType") or ""
            unit = det.get("Department") or ""
            deadline = iso_date(det.get("ExternalPostedEndDate") or "")
        except Exception:
            pass  # details are optional
        out.append(job(ORG, rid, q.get("Title", ""),
                       "https://jobs.greenclimate.fund/en/sites/%s/job/%s" % (SITE, rid),
                       location=q.get("PrimaryLocation") or "",
                       grade=grade, unit=unit,
                       posted=iso_date(q.get("PostedDate") or ""),
                       deadline=deadline or iso_date(q.get("PostingEndDate") or "")))
    return out


def _consultant_jobs():
    out, seen, start = [], set(), 0
    while True:
        r = session.get(CONSULT + "/search/", params={"q": "", "startrow": start},
                        timeout=TIMEOUT)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        rows = soup.select("tr.data-row")
        new = 0
        for tr in rows:
            a = tr.select_one("a.jobTitle-link[href]")
            if not a:
                continue
            m = re.search(r"/(\d+)/?$", a["href"])
            jid = "c" + (m.group(1) if m else a["href"])
            if jid in seen:
                continue
            seen.add(jid)
            new += 1

            def cell(cls):
                el = tr.select_one("td.%s" % cls)
                return el.get_text(" ", strip=True) if el else ""

            out.append(job(ORG, jid, a.get_text(" ", strip=True), CONSULT + a["href"],
                           location=cell("colLocation"),
                           grade=cell("colDepartment") or "Consultant",
                           posted=iso_date(cell("colFacility")),
                           deadline=iso_date(cell("colShifttype"))))
        total_m = re.search(r"Results\s*<b>[^<]*</b>\s*of\s*<b>(\d+)</b>", r.text)
        total = int(total_m.group(1)) if total_m else 0
        start += len(rows)
        if not rows or not new or start >= total:
            break
    return out


def fetch():
    return _orc_jobs() + _consultant_jobs()
