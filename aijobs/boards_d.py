"""Adapters for hosted ATSs used by agent D's organizations (not in scraper/boards.py or aijobs/boards.py)."""
from scraper.common import get, html_text, job, soup, text


def jazzhr(org: str, slug: str) -> list:
    """JazzHR / Resumator public board (<slug>.applytojob.com/apply): a server-rendered list of
    li.list-group-item (title link, location). No dates; the posting page (div#job-description) is the
    description, read by jazzhr_describe(). An empty board has no list-group at all, but the page
    still carries the h2 "Current Openings"; a page without that heading raises."""
    s = soup(get("https://%s.applytojob.com/apply" % slug).text)
    if not s.select_one("h2.page-title") and not s.select_one("ul.list-group"):
        raise RuntimeError("JazzHR board layout changed: " + slug)
    out = []
    for li in s.select("ul.list-group > li.list-group-item"):
        a = li.select_one(".list-group-item-heading a")
        if not a:
            continue
        url = a["href"]
        parts = url.rstrip("/").split("/")
        loc = text(li.select_one("ul.list-inline li"))
        out.append(job(org, parts[-2] if len(parts) > 1 else parts[-1], text(a), url, location=loc))
    return out


def jazzhr_describe(j: dict) -> str:
    d = soup(get(j["url"]).text).select_one("#job-description")
    return html_text(str(d)) if d is not None else ""


def _json(url, **kw):
    r = get(url, **kw)
    return r.json()


def ukg_ready(org: str, company: str, host: str = "secure7.saashr.com") -> list:
    """UKG Ready (saashr.com) career portal <host>/ta/<company>.careers, a single-page app over
    the public JSON endpoint /ta/rest/ui/recruitment/companies/|<company>/job-requisitions (all
    requisitions, paged by offset/size; no posting date or closing date). The list carries a
    truncated description; ukg_ready_describe() reads the single requisition. The posting's own page
    is <portal>?ShowJob=<id>. Raises when the payload has no job_requisitions."""
    base = "https://%s/ta/rest/ui/recruitment/companies/%%7C%s/job-requisitions" % (host, company)
    out, offset = [], 0
    while True:
        d = _json(base, params={"offset": offset, "size": 100})
        if "job_requisitions" not in d:
            raise RuntimeError("UKG Ready payload changed: " + company)
        rows = d["job_requisitions"]
        for j in rows:
            loc = j.get("selected_loc_value_for_cp_display") or ""
            l = j.get("location") or {}
            if not loc:
                loc = ", ".join(x for x in (l.get("city"), l.get("state"), l.get("country")) if x)
            elif j.get("is_remote_job") and "remote" not in loc.lower():
                loc += " (remote)"
            cats = [c.split(":", 1)[1].strip() for c in (j.get("job_categories") or [])
                    if c.lower().startswith("division:")]
            out.append(job(org, str(j["id"]), j.get("job_title", ""),
                           "https://%s/ta/%s.careers?ShowJob=%s" % (host, company, j["id"]),
                           location=loc, unit=", ".join(cats),
                           grade=(j.get("employee_type") or {}).get("name", "")))
        offset += len(rows)
        if not rows or offset >= (d.get("_paging") or {}).get("total", 0):
            return out


def ukg_ready_describe(j: dict, company: str, host: str = "secure7.saashr.com") -> str:
    d = _json("https://%s/ta/rest/ui/recruitment/companies/%%7C%s/job-requisitions/%s"
              % (host, company, j["id"].rsplit(":", 1)[-1]))
    return "\n".join(html_text(d.get(k) or "") for k in ("job_preview", "job_description", "job_requirement")
                     if d.get(k))


def eightfold(org: str, host: str, domain: str) -> list:
    """Eightfold "PCSX" careers site (<host>/careers; same API as aijobs/sources/microsoft.py): search
    returns 10 positions a page. Postings carry a posted date, department and locations; the
    description is read by eightfold_describe(). Raises if fewer than 90% of the stated count is read."""
    from datetime import datetime, timezone
    api = "https://%s/api/pcsx/" % host
    out, seen, start, total = [], set(), 0, None
    while total is None or start < total:
        d = _json(api + "search", params={"domain": domain, "query": "", "start": start,
                                          "sort_by": "timestamp"})["data"]
        total = d.get("count") or 0
        rows = d.get("positions") or []
        if not rows:
            break
        for p in rows:
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            ts = p.get("postedTs") or p.get("creationTs")
            out.append(job(org, str(p["id"]), p.get("name", ""), "https://%s/careers/job/%s" % (host, p["id"]),
                           location="; ".join(p.get("locations") or []), unit=p.get("department") or "",
                           posted=datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d") if ts else ""))
        start += 10
    if len(out) < 0.9 * (total or 0):
        raise RuntimeError("read %d of %d jobs" % (len(out), total))
    return out


def eightfold_describe(j: dict, domain: str) -> str:
    host = j["url"].split("/")[2]
    d = _json("https://%s/api/pcsx/position_details" % host,
              params={"domain": domain, "position_id": j["url"].rsplit("/", 1)[-1], "hl": "en"})["data"]
    return html_text(d.get("jobDescription") or "")


ADP_API = "https://workforcenow.adp.com/mascsr/default/careercenter/public/events/staffing/v1/job-requisitions"


def adp_wfn(org: str, cid: str, ccid: str) -> list:
    """ADP Workforce Now recruitment widget (<recruitment-current-openings cid=... ccid=...> on the
    org's own page): public JSON job-requisitions list ($top/$skip). Title, locations, post date, pay
    range in the description only; no closing date. Posting page: the recruitment.html deep link by
    ExternalJobID. Description via adp_wfn_describe()."""
    out, skip = [], 0
    while True:
        d = _json(ADP_API, params={"cid": cid, "ccId": ccid, "lang": "en_US", "locale": "en_US",
                                   "$top": 50, "$skip": skip})
        if "jobRequisitions" not in d:
            raise RuntimeError("ADP WFN payload changed: " + cid)
        rows = d["jobRequisitions"]
        for j in rows:
            ext = ""
            for f in (j.get("customFieldGroup") or {}).get("stringFields") or []:
                if (f.get("nameCode") or {}).get("codeValue") == "ExternalJobID":
                    ext = f.get("stringValue") or ""
            locs = [(l.get("nameCode") or {}).get("shortName", "").strip() for l in j.get("requisitionLocations") or []]
            url = ("https://workforcenow.adp.com/mascsr/default/mdf/recruitment/recruitment.html"
                   "?cid=%s&ccId=%s&lang=en_US&jobId=%s" % (cid, ccid.split("_")[0], ext))
            out.append(job(org, j["itemID"], j.get("requisitionTitle", ""), url,
                           location="; ".join(x for x in locs if x),
                           grade=(j.get("workLevelCode") or {}).get("shortName", ""),
                           posted=(j.get("postDate") or "")[:10]))
        skip += len(rows)
        if not rows or skip >= ((d.get("meta") or {}).get("totalNumber") or 0):
            return out


def adp_wfn_describe(j: dict, cid: str, ccid: str) -> str:
    d = _json("%s/%s" % (ADP_API, j["id"].split(":", 1)[1]),
              params={"cid": cid, "ccId": ccid, "lang": "en_US", "locale": "en_US"})
    return html_text(d.get("requisitionDescription") or "")


def paylocity(org: str, guid: str) -> list:
    """Paylocity recruiting board (recruiting.paylocity.com/recruiting/jobs/All/<guid>): the page embeds
    `window.pageData = {...,"Jobs":[...]}`. Each job has JobId, JobTitle, HiringDepartment,
    LocationName / JobLocation, IsRemote and PublishedDate; the posting page is
    /Recruiting/Jobs/Details/<JobId>. No closing date. NOTE: written against a board that had no
    openings (field names from Paylocity's usual payload, not seen with data); raises when pageData or
    its "Jobs" list is missing, and a job without JobId/JobTitle raises too, so a different payload
    fails loudly."""
    import json
    import re
    t = get("https://recruiting.paylocity.com/recruiting/jobs/All/" + guid).text
    m = re.search(r"window\.pageData\s*=\s*(\{.*?\});\s*\n", t, re.S)
    if not m:
        raise RuntimeError("Paylocity pageData missing: " + guid)
    d = json.loads(m.group(1))
    if not isinstance(d.get("Jobs"), list):
        raise RuntimeError("Paylocity Jobs list missing: " + guid)
    out = []
    for j in d["Jobs"]:
        jid, title = str(j["JobId"]), j["JobTitle"]
        l = j.get("JobLocation") or {}
        loc = j.get("LocationName") or ", ".join(x for x in (l.get("City"), l.get("State"), l.get("Country")) if x)
        if j.get("IsRemote") and "remote" not in loc.lower():
            loc = (loc + " (remote)").strip()
        out.append(job(org, jid, title, "https://recruiting.paylocity.com/Recruiting/Jobs/Details/" + jid,
                       location=loc, unit=j.get("HiringDepartment") or "",
                       posted=(j.get("PublishedDate") or "")[:10]))
    return out


def paylocity_describe(j: dict) -> str:
    s = soup(get(j["url"]).text)
    el = s.select_one(".job-preview-details, .job-listing-body, #job-preview, main") or s
    return html_text(str(el))
