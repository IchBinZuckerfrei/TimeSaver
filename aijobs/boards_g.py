"""Adapters for hosted application systems used by research institutes (agent G).

adp(): ADP Workforce Now recruitment ("mascsr" career centre), public JSON, no key. The list has no
description; adp_describe() reads one requisition's detail (itemID is the part of the job id after
"<org>:").
"""
from scraper.common import TIMEOUT, get, html_text, iso_date, job, session, soup, text

ADP = "https://workforcenow.adp.com/mascsr/default/"


def _api(cid, ccid):
    return {"cid": cid, "ccId": ccid, "lang": "en_US", "locale": "en_US"}


def adp(org, cid, ccid="19000101_000001", unit_field="JobClass"):
    """All requisitions of an ADP Workforce Now career centre (cid = the GUID in its URL).
    The posting URL is the career centre's own recruitment page for the requisition."""
    r = session.get(ADP + "careercenter/public/events/staffing/v1/job-requisitions",
                    params=dict(_api(cid, ccid), **{"$top": "200"}), timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for q in r.json()["jobRequisitions"]:
        strs = {(f.get("nameCode") or {}).get("codeValue"): f.get("stringValue")
                for f in (q.get("customFieldGroup") or {}).get("stringFields") or []}
        locs = []
        for l in q.get("requisitionLocations") or []:
            n = (l.get("nameCode") or {}).get("shortName") or ""
            if n and n not in locs:
                locs.append(n)
        ext = strs.get("ExternalJobID") or q.get("clientRequisitionID") or ""
        url = ("%smdf/recruitment/recruitment.html?cid=%s&ccId=%s&jobId=%s&source=CC2&lang=en_US"
               % (ADP, cid, ccid, ext))
        out.append(job(org, q["itemID"], q.get("requisitionTitle", ""), url,
                       location="; ".join(locs), grade=(q.get("workLevelCode") or {}).get("shortName") or "",
                       unit=strs.get(unit_field) or "", posted=iso_date((q.get("postDate") or "")[:10])))
    return out


def adp_describe(cid, ccid="19000101_000001"):
    """describe(job) for a module over adp()."""
    def describe(j):
        item = j["id"].split(":", 1)[1]
        r = session.get(ADP + "careercenter/public/events/staffing/v1/job-requisitions/" + item,
                        params=_api(cid, ccid), timeout=TIMEOUT)
        r.raise_for_status()
        return html_text(r.json().get("requisitionDescription") or "")
    return describe


def saashr(org, company, host="secure6.saashr.com"):
    """UKG Workforce Ready / Talent Acquisition career site (host/ta/<company>.careers), public JSON
    (the site's own REST calls). The list returns a short description; saashr_describe() reads the
    requisition's detail (description and requirements). No dates are published."""
    base = "https://%s/ta/rest/ui/recruitment/companies/%%7C%s/job-requisitions" % (host, company)
    r = session.get(base, params={"offset": 0, "size": 200}, headers={"Accept": "application/json"},
                    timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for q in r.json()["job_requisitions"]:
        l = q.get("location") or {}
        loc = ", ".join(x for x in (l.get("address_line_1") if not l.get("city") else "",
                                    l.get("city"), l.get("state"), l.get("country")) if x)
        if l.get("address_line_1") and l.get("city") and "open to" in l["address_line_1"].lower():
            loc = "%s (%s)" % (l["address_line_1"], loc)
        out.append(job(org, str(q["id"]), q.get("job_title", ""),
                       "https://%s/ta/%s.careers?ShowJob=%s" % (host, company, q["id"]),
                       location=loc, grade=(q.get("employee_type") or {}).get("name") or ""))
    return out


def saashr_describe(company, host="secure6.saashr.com"):
    """describe(job) for a module over saashr()."""
    def describe(j):
        r = session.get("https://%s/ta/rest/ui/recruitment/companies/%%7C%s/job-requisitions/%s"
                        % (host, company, j["id"].split(":", 1)[1]),
                        headers={"Accept": "application/json"}, timeout=TIMEOUT)
        r.raise_for_status()
        d = r.json()
        return html_text("\n".join(d.get(k) or "" for k in ("job_description", "job_requirement")))
    return describe


def trakstar(org, slug):
    """Trakstar Hire career site: one card per opening (title, location, work type). No dates.
    Raises if the page has neither openings nor its 'Jobs at ...' heading (layout gone)."""
    base = "https://%s.hire.trakstar.com" % slug
    s = soup(get(base + "/").text)
    cards = s.select(".js-careers-page-job-list-item")
    if not cards and "trakstar" not in s.get_text().lower():
        raise RuntimeError("Trakstar career page layout not recognised: " + base)
    out = []
    for c in cards:
        href = c.get("data-href") or c.select_one("a")["href"]
        meta = text(c.select_one(".js-job-list-opening-meta"))
        out.append(job(org, href.strip("/").rsplit("/", 1)[-1], text(c.select_one("h3")),
                       base + href, location=text(c.select_one(".js-job-list-opening-loc")),
                       grade=meta))
    return out
