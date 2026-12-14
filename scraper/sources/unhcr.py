"""UNHCR vacancies from its public Workday site.

https://unhcr.wd3.myworkdayjobs.com/en-US/External (tenant "unhcr", site "External";
the www.unhcr.org careers pages are behind a Cloudflare challenge, Workday is not). The CXS search API gives title/location/req id/"Posted N Days
Ago"; grade comes from re-querying each value of the site's Grade facet.
Closing dates are only on the individual posting pages, so deadline is blank.
"""
import re
from datetime import datetime, timedelta, timezone

from scraper.common import TIMEOUT, WORKDAY_LOCK, job, session

ORG = "UNHCR"
HOST = "unhcr.wd3.myworkdayjobs.com"
TENANT = "unhcr"
SITE = "External"
PUBLIC = "https://unhcr.wd3.myworkdayjobs.com/en-US/External"
GRADE_FACET = "CF_LRV_Job_requisitions__grade_Extended"
UNIT_FACET = "jobFamilyGroup"
TYPE_FACET = "workerSubType"  # contract type, used as grade when a posting has no grade


def _posted(text):
    """'Posted Today' / 'Posted Yesterday' / 'Posted 3 Days Ago' -> ISO date."""
    today = datetime.now(timezone.utc).date()
    t = (text or "").lower()
    if "today" in t:
        return today.isoformat()
    if "yesterday" in t:
        return (today - timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)\s+days? ago", t)
    if m and "+" not in t:
        return (today - timedelta(days=int(m.group(1)))).isoformat()
    return ""


def _search(api, facets=None, page=20, max_jobs=3000):
    out, offset, total, first = [], 0, None, None
    while total is None or offset < min(total, max_jobs):
        r = session.post(api, json={"limit": page, "offset": offset, "searchText": "",
                                    "appliedFacets": facets or {}}, timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        if first is None:
            first = data
        if total is None:
            total = data.get("total", 0)
        postings = data.get("jobPostings") or []
        if not postings:
            break
        out += postings
        offset += len(postings)
    return out, (first or {})


def _facet_values(data, param):
    def walk(facets):
        for f in facets or []:
            if f.get("facetParameter") == param:
                return f.get("values") or []
            vals = walk(f.get("values")) if isinstance(f.get("values"), list) else None
            if vals:
                return vals
        return None
    return walk(data.get("facets")) or []


def _label(data, param, api):
    """Map externalPath -> facet value descriptor by re-querying each value."""
    labels = {}
    for v in _facet_values(data, param):
        if not v.get("id"):
            continue
        try:
            posts, _ = _search(api, {param: [v["id"]]})
        except Exception:
            continue
        for p in posts:
            labels.setdefault(p.get("externalPath"),
                              re.sub(r"\s*\(Job Family Group\)$", "", v.get("descriptor", "")))
    return labels


def workday_full(org, host, tenant, site, public, grade_facet, unit_facet, type_facet=None):
    api = "https://%s/wday/cxs/%s/%s/jobs" % (host, tenant, site)
    postings, data = _search(api)
    grades = _label(data, grade_facet, api) if grade_facet else {}
    units = _label(data, unit_facet, api) if unit_facet else {}
    types = _label(data, type_facet, api) if type_facet else {}
    out = []
    for p in postings:
        path = p.get("externalPath", "")
        # path ends in "_JR129049-2": requisition + posting suffix (one requisition
        # can be posted several times, e.g. per duty station)
        req = path.rsplit("_", 1)[-1] if "_" in path else ((p.get("bulletFields") or [path])[0])
        out.append(job(org, req, p.get("title", ""), public + path,
                       location=p.get("locationsText", ""),
                       grade=grades.get(path) or types.get(path, ""), unit=units.get(path, ""),
                       posted=_posted(p.get("postedOn"))))
    return out


def fetch():
    with WORKDAY_LOCK:
        return workday_full(ORG, HOST, TENANT, SITE, PUBLIC, GRADE_FACET, UNIT_FACET, TYPE_FACET)
