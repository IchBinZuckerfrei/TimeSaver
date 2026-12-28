"""UNHCR vacancies from its public Workday site.

https://unhcr.wd3.myworkdayjobs.com/en-US/External (tenant "unhcr", site "External";
the www.unhcr.org careers pages are behind a Cloudflare challenge, Workday is not). The CXS search API gives title/location/req id/"Posted N Days
Ago"; grade comes from re-querying each value of the site's Grade facet.
Closing dates are only in the posting details (/wday/cxs/unhcr/External/job/...), whose
description has a "Deadline for Applications  December 23, 2026" row (the posting's
endDate is the day after). No closing time or zone is stated; the user asked to read such a date as
the end of that day in Geneva (HQ), so DEADLINE_TZ makes run.py set deadline_at to 23:59 there.
"""
import re
from datetime import datetime, timedelta, timezone

from scraper.common import TIMEOUT, WORKDAY_LOCK, Challenged, iso_date, job, pmap, session
from scraper.common import workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "UNHCR"
HOST = "unhcr.wd3.myworkdayjobs.com"
TENANT = "unhcr"
SITE = "External"
PUBLIC = "https://unhcr.wd3.myworkdayjobs.com/en-US/External"
GRADE_FACET = "CF_LRV_Job_requisitions__grade_Extended"
UNIT_FACET = "jobFamilyGroup"
TYPE_FACET = "workerSubType"  # contract type, used as grade when a posting has no grade
DEADLINE_TZ = "Europe/Zurich"  # Geneva: a date-only deadline closes at 23:59 here (run.zone_deadline)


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
        except Challenged:  # bot challenge: fail the source, it keeps its last postings
            raise
        except Exception:
            continue
        for p in posts:
            labels.setdefault(p.get("externalPath"),
                              re.sub(r"\s*\(Job Family Group\)$", "", v.get("descriptor", "")))
    return labels


def _deadline(api, path):
    """'Deadline for Applications' date from one posting's detail JSON ('' on failure)."""
    try:
        r = session.get(api.rsplit("/", 1)[0] + path, timeout=TIMEOUT)
        r.raise_for_status()
        desc = (r.json().get("jobPostingInfo") or {}).get("jobDescription") or ""
    except Challenged:  # bot challenge: fail the source, it keeps its last postings
        raise
    except Exception:
        return ""
    t = " ".join(re.sub(r"<[^>]+>", " ", desc).replace("&nbsp;", " ").split())
    m = re.search(r"Deadline for Applications?\s*:?\s*([A-Z][a-z]+ \d{1,2}, \d{4})", t)
    return iso_date(m.group(1)) if m else ""


def workday_full(org, host, tenant, site, public, grade_facet, unit_facet, type_facet=None):
    api = "https://%s/wday/cxs/%s/%s/jobs" % (host, tenant, site)
    postings, data = _search(api)
    grades = _label(data, grade_facet, api) if grade_facet else {}
    units = _label(data, unit_facet, api) if unit_facet else {}
    types = _label(data, type_facet, api) if type_facet else {}
    deadlines = pmap(lambda p: _deadline(api, p.get("externalPath", "")), postings, workers=3)
    out = []
    for p, deadline in zip(postings, deadlines):
        path = p.get("externalPath", "")
        # path ends in "_JR129049-2": requisition + posting suffix (one requisition
        # can be posted several times, e.g. per duty station)
        req = path.rsplit("_", 1)[-1] if "_" in path else ((p.get("bulletFields") or [path])[0])
        out.append(job(org, req, p.get("title", ""), public + path,
                       location=p.get("locationsText", ""),
                       grade=grades.get(path) or types.get(path, ""), unit=units.get(path, ""),
                       posted=_posted(p.get("postedOn")), deadline=deadline))
    return out


def fetch():
    with WORKDAY_LOCK:
        return workday_full(ORG, HOST, TENANT, SITE, PUBLIC, GRADE_FACET, UNIT_FACET, TYPE_FACET)
