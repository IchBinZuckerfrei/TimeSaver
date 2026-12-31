"""Adapters of agent B's Private Sector sources: Oracle Recruiting Cloud (JPMorgan, Uber),
Eightfold (PayPal) and Goldman Sachs's GraphQL API (higher.gs.com)."""
from datetime import datetime, timezone
import re

from scraper.common import TIMEOUT, html_text, iso_date, job, session

ORACLE_PAGE = 200  # the candidate-experience API serves up to 200 requisitions a request


def oracle_list(org: str, host: str, site: str, job_url: str) -> list:
    """Every requisition of an Oracle Recruiting Cloud career site (list only, no description:
    pair with oracle_describer). job_url has one %s for the requisition id."""
    api = "https://%s/hcmRestApi/resources/latest/recruitingCEJobRequisitions" % host
    out, offset, total = [], 0, None
    while total is None or offset < total:
        r = session.get(api, params={
            "onlyData": "true", "expand": "requisitionList.secondaryLocations",
            "finder": "findReqs;siteNumber=%s,limit=%d,offset=%d,sortBy=POSTING_DATES_DESC"
                      % (site, ORACLE_PAGE, offset)}, timeout=TIMEOUT)
        r.raise_for_status()
        item = (r.json().get("items") or [{}])[0]
        total = item.get("TotalJobsCount")
        batch = item.get("requisitionList")
        if total is None or batch is None:
            raise RuntimeError("unexpected Oracle response from " + host)
        if not batch:
            break
        for q in batch:
            rid = str(q["Id"])
            locs = [q.get("PrimaryLocation") or ""] + [
                s.get("Name") or "" for s in q.get("secondaryLocations") or []]
            out.append(job(org, rid, q.get("Title", ""), job_url % rid,
                           location="; ".join(dict.fromkeys(l for l in locs if l)),
                           unit=q.get("JobFamily") or q.get("JobFunction") or "",
                           posted=iso_date(q.get("PostedDate") or ""),
                           deadline=iso_date(q.get("PostingEndDate") or "")))
        offset += len(batch)
    return out


def oracle_describer(host: str, site: str):
    """describe(job) for an oracle_list module: the requisition details (id from job["id"])."""
    def describe(j: dict) -> str:
        rid = j["id"].split(":", 1)[1]
        r = session.get("https://%s/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails" % host,
                        params={"onlyData": "true",
                                "finder": 'ById;Id="%s",siteNumber=%s' % (rid, site)}, timeout=TIMEOUT)
        r.raise_for_status()
        d = (r.json().get("items") or [{}])[0]
        return html_text("\n".join(d.get(k) or "" for k in (
            "ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")))
    return describe


def eightfold(org: str, host: str, domain: str) -> list:
    """Eightfold career site (PCSX API): 10 positions a request. Pair with eightfold_describe."""
    api = "https://%s/api/pcsx/search" % host
    out, start, total = [], 0, None
    while total is None or start < total:
        r = session.get(api, params={"domain": domain, "query": "", "start": start, "num": 10,
                                     "sort_by": "timestamp"}, timeout=TIMEOUT)
        r.raise_for_status()
        d = (r.json().get("data") or {})
        if "positions" not in d:
            raise RuntimeError("unexpected Eightfold response from " + host)
        total = d.get("count") or 0
        rows = d["positions"]
        if not rows:
            break
        for p in rows:
            ts = p.get("postedTs")
            posted = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d") if ts else ""
            out.append(job(org, str(p.get("displayJobId") or p["id"]), p.get("name", ""),
                           "https://%s/careers/job/%s?domain=%s" % (host, p["id"], domain),
                           location="; ".join(p.get("locations") or []),
                           unit=p.get("department") or "", posted=posted))
        start += len(rows)
    return out


def eightfold_describe(j: dict) -> str:
    m = re.match(r"https://([^/]+)/careers/job/(\d+)\?domain=(.+)", j["url"])
    host, pid, domain = m.groups()
    r = session.get("https://%s/api/pcsx/position_details" % host,
                    params={"position_id": pid, "domain": domain, "hl": "en"}, timeout=TIMEOUT)
    r.raise_for_status()
    return html_text((r.json().get("data") or {}).get("jobDescription") or "")


GS_API = "https://api-higher.gs.com/gateway/api/v1/graphql"
GS_SEARCH = ("query($i:RoleSearchQueryInput!){roleSearch(searchQueryInput:$i){totalCount items{"
             "roleId jobTitle jobFunction division locations{primary state country city} "
             "jobType{description} externalSource{sourceId}}}}")
GS_PAGE = 100


def goldman(org: str) -> list:
    """higher.gs.com roles (the site's own GraphQL API): experiences PROFESSIONAL and
    EARLY_CAREER. No posting date in the list."""
    out, page, total = [], 0, None
    while total is None or len(out) < total:
        r = session.post(GS_API, json={"query": GS_SEARCH, "variables": {"i": {
            "page": {"pageSize": GS_PAGE, "pageNumber": page},
            "sort": {"sortStrategy": "POSTED_DATE", "sortOrder": "DESC"}, "filters": [],
            "experiences": ["PROFESSIONAL", "EARLY_CAREER"], "searchTerm": ""}}}, timeout=TIMEOUT)
        r.raise_for_status()
        rs = ((r.json().get("data") or {}).get("roleSearch"))
        if rs is None:
            raise RuntimeError("unexpected Goldman Sachs response: %s" % r.text[:200])
        total = rs["totalCount"]
        if not rs["items"]:
            break
        for p in rs["items"]:
            sid = (p.get("externalSource") or {}).get("sourceId") or p["roleId"]
            locs = []
            for l in sorted(p.get("locations") or [], key=lambda l: not l.get("primary")):
                s = ", ".join(x for x in (l.get("city"), l.get("state"), l.get("country")) if x)
                if s and s not in locs:
                    locs.append(s)
            out.append(job(org, str(sid), p.get("jobTitle", ""), "https://higher.gs.com/roles/%s" % sid,
                           location="; ".join(locs),
                           grade=(p.get("jobType") or {}).get("description") or "",
                           unit=" · ".join(x for x in (p.get("division"), p.get("jobFunction")) if x)))
        page += 1
    return out


def goldman_describe(j: dict) -> str:
    sid = j["url"].rsplit("/", 1)[-1]
    r = session.post(GS_API, json={"query": "query($e:String!){role(externalSourceId:$e){descriptionHtml}}",
                                   "variables": {"e": sid}}, timeout=TIMEOUT)
    r.raise_for_status()
    return html_text(((r.json().get("data") or {}).get("role") or {}).get("descriptionHtml") or "")
