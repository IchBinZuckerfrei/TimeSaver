"""WFP vacancies from its public Workday site.

https://www.wfp.org/careers/job-openings redirects to
https://wd3.myworkdaysite.com/recruiting/wfp/job_openings (tenant "wfp", site
"job_openings"). The CXS search API gives title/location/req id/"Posted N Days
Ago"; grade comes from re-querying each value of the site's Grade facet.
The list has no closing date, so each posting's public detail JSON
(/wday/cxs/wfp/job_openings/job/...) is read once; its description ends with a
generated line such as "DEADLINE FOR APPLICATIONS 27 December 2026-23:59-GMT+01:00
West Africa Standard Time (Lagos)", which gives the exact closing instant.
"""
import re
import time
from datetime import datetime, timedelta, timezone

from scraper.common import TIMEOUT, WORKDAY_LOCK, Challenged, instant, job, session

ORG = "WFP"
HOST = "wd3.myworkdaysite.com"
TENANT = "wfp"
SITE = "job_openings"
PUBLIC = "https://wd3.myworkdaysite.com/recruiting/wfp/job_openings"
GRADE_FACET = "Management_Level"
UNIT_FACET = "jobFamilyGroup"
TYPE_FACET = None  # contract type, used as grade when a posting has no grade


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


_DEADLINE_RE = re.compile(r"DEADLINE FOR APPLICATIONS\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})\s*-\s*"
                          r"(\d{1,2}:\d{2})\s*-\s*GMT\s*([+-]\d{1,2}:\d{2})?")


def _deadline(api, path, delay=0.3):
    """(local date, closing instant, description HTML) from the posting's detail JSON;
    empty strings where absent."""
    time.sleep(delay)  # stay well under Workday's burst limit
    try:
        r = session.get(api.rsplit("/", 1)[0] + path, timeout=TIMEOUT)
        r.raise_for_status()
        desc = (r.json().get("jobPostingInfo") or {}).get("jobDescription") or ""
    except Challenged:  # bot challenge: fail the source, it keeps its last postings
        raise
    except Exception:
        return "", "", ""
    m = _DEADLINE_RE.search(" ".join(re.sub(r"<[^>]+>", " ", desc).split()))
    if not m:
        return "", "", desc
    try:
        day = datetime.strptime(m.group(1), "%d %B %Y").strftime("%Y-%m-%d")
    except ValueError:
        return "", "", desc
    hh, mm = m.group(2).split(":")
    off = m.group(3) or "+00:00"  # bare 'GMT' = UTC (e.g. Abidjan, Dakar)
    sign, oh, om = off[0], off[1:].split(":")[0], off.split(":")[1]
    at = instant("%sT%02d:%s:00%s%02d:%s" % (day, int(hh), mm, sign, int(oh), om))
    return day, at, desc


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
        deadline, deadline_at, desc = _deadline(api, path)
        out.append(job(org, req, p.get("title", ""), public + path,
                       location=p.get("locationsText", ""),
                       grade=grades.get(path) or types.get(path, ""), unit=units.get(path, ""),
                       posted=_posted(p.get("postedOn")), deadline=deadline,
                       deadline_at=deadline_at, description=desc))
    return out


def fetch():
    with WORKDAY_LOCK:
        return workday_full(ORG, HOST, TENANT, SITE, PUBLIC, GRADE_FACET, UNIT_FACET, TYPE_FACET)
