"""Rockefeller Foundation - ADP Workforce Now recruitment (workforcenow.adp.com).

rockefellerfoundation.org/about-us/careers links to ADP's career center (cid below). Its
public JSON (/mascsr/default/careercenter/public/events/staffing/v1/job-requisitions) lists
every requisition with title, location(s), posting date and salary band; the per-requisition
call adds the description (HTML). No closing date or grade is published (the pay range is
not a grade). Apply link: the career center's recruitment page with ?jobId=<requisition>. Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board."""
from scraper.boards import roles
from scraper.common import TIMEOUT, html_text, iso_date, job, session

ORG = "Rockefeller Foundation"
CID = "24726181-f57f-46a1-824d-3c8a89c3328a"
API = ("https://workforcenow.adp.com/mascsr/default/careercenter/public/events/staffing/"
       "v1/job-requisitions")
PARAMS = {"cid": CID, "ccId": "19000101_000001", "lang": "en_US"}
PAGE = ("https://workforcenow.adp.com/mascsr/default/mdf/recruitment/recruitment.html"
        "?cid=%s&ccId=19000101_000001&type=MP&lang=en_US" % CID)


def _location(q):
    return "; ".join(l.get("nameCode", {}).get("shortName", "").strip()
                     for l in q.get("requisitionLocations", [])
                     if l.get("nameCode", {}).get("shortName", "").strip())


def fetch():
    r = session.get(API, params=dict(PARAMS, **{"$top": "100"}), timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for q in r.json().get("jobRequisitions", []):
        item = q["itemID"]
        out.append(job(ORG, item, q.get("requisitionTitle", ""),
                       "%s&jobId=%s" % (PAGE, q.get("clientRequisitionID") or item),
                       location=_location(q), posted=iso_date((q.get("postDate") or "")[:10])))
    return roles(ORG, out)


def describe(j):
    item = j["id"].split(":", 1)[1]
    r = session.get("%s/%s" % (API, item), params=PARAMS, timeout=TIMEOUT)
    r.raise_for_status()
    return html_text(r.json().get("requisitionDescription") or "")
