"""IOM - Oracle Recruiting Cloud (Candidate Experience site CX_1001).

Linked from https://www.iom.int/iom-career-gateways. Uses the public HCM REST resource
behind the Candidate Experience page (recruitingCEJobRequisitions, finder=findReqs).
The list rows carry no grade, so grades come from the site's flexfield facets: one
extra filtered query per grade / staff-category value maps requisition ids to values.
  AttributeChar6 = grade (G-5, NO-A, P-3, 'UG' = ungraded)
  AttributeChar5 = category (General Service, Consultant, Intern, Professional, ...)
Exact closing instants come from the per-posting details resource
(recruitingCEJobRequisitionDetails.ExternalPostedEndDate, an ISO timestamp with offset,
e.g. '2026-12-28T21:55:00+00:00' = 23:55 Cairo time); one request per posting,
which also returns the full description (External{Description,Responsibilities,Qualifications}Str).
The list's PostingEndDate is just the UTC date of that instant, so `deadline` is the
instant's date in the duty-station country's zone when the country has a single zone.
"""
import os
import zoneinfo

from scraper.common import TIMEOUT, instant, job, local_date, pmap, session

ORG = "IOM"
HOST = "https://fa-evlj-saasfaprod1.fa.ocs.oraclecloud.com"
SITE = "CX_1001"
API = HOST + "/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
DETAILS = HOST + "/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails"
GRADE_ATTR, CATEGORY_ATTR = "AttributeChar6", "AttributeChar5"


def _query(offset, limit, extra="", facets=False):
    finder = f"findReqs;siteNumber={SITE},limit={limit},offset={offset},sortBy=POSTING_DATES_DESC"
    if facets:
        finder += ",facetsList=FLEX_FIELDS"
    finder += extra
    params = {"onlyData": "true", "expand": "requisitionList.secondaryLocations,flexFieldsFacet.values",
              "finder": finder}
    r = session.get(API, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    items = r.json().get("items") or []
    return items[0] if items else {}


def _all(extra="", facets=False, page=100, max_jobs=5000):
    reqs, offset, total, first = [], 0, None, None
    while offset < max_jobs:
        data = _query(offset, page, extra, facets and first is None)
        if first is None:
            first = data
            total = int(data.get("TotalJobsCount") or 0)
        rows = data.get("requisitionList") or []
        if not rows:
            break
        reqs += rows
        offset += len(rows)
        if offset >= total:
            break
    return reqs, (first or {})


def _ids_by_facet(facets, attr):
    """{requisition id: facet value} for one flexfield, via one filtered query per value."""
    out = {}
    for f in facets:
        if f.get("Name") != attr:
            continue
        for v in f.get("values") or []:
            name = v.get("Name") or v.get("Id")
            if not name:
                continue
            rows, _ = _all(f',selectedFlexFieldsFacets="{attr}|{name}"')
            for r in rows:
                out[str(r.get("Id"))] = name
    return out


def _country_zones():
    """{ISO country code: IANA zone} for countries with exactly one zone (zone.tab)."""
    zones = {}
    for d in zoneinfo.TZPATH:
        try:
            with open(os.path.join(d, "zone.tab"), encoding="utf-8") as f:
                for line in f:
                    if line.strip() and not line.startswith("#"):
                        cols = line.split("\t")
                        zones.setdefault(cols[0], []).append(cols[2].strip())
            break
        except OSError:
            continue
    return {cc: z[0] for cc, z in zones.items() if len(z) == 1}


def _closing(rid):
    """(exact closing instant, country code, description HTML) of one requisition;
    '' parts on failure."""
    try:
        r = session.get(DETAILS, params={"onlyData": "true",
                                         "finder": f'ById;Id="{rid}",siteNumber={SITE}'},
                        timeout=TIMEOUT)
        r.raise_for_status()
        d = (r.json().get("items") or [{}])[0]
        desc = "\n".join(d.get(k) or "" for k in (
            "ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr"))
        return (instant(d.get("ExternalPostedEndDate") or ""), d.get("PrimaryLocationCountry") or "",
                desc.strip())
    except Exception:
        return "", "", ""  # details are optional


def fetch():
    reqs, first = _all(facets=True)
    facets = first.get("flexFieldsFacet") or []
    grades = _ids_by_facet(facets, GRADE_ATTR)
    cats = _ids_by_facet(facets, CATEGORY_ATTR)

    uniq, seen = [], set()
    for r in reqs:
        rid = str(r.get("Id", ""))
        if rid and rid not in seen:
            seen.add(rid)
            uniq.append(r)
    closing = pmap(_closing, [str(r["Id"]) for r in uniq], workers=6)

    tz_of = _country_zones()
    out = []
    for r, (at, cc, desc) in zip(uniq, closing):
        rid = str(r["Id"])
        grade = grades.get(rid, "")
        if not grade or grade.upper() == "UG":  # ungraded -> show the category instead
            grade = cats.get(rid, grade)
        locs = [r.get("PrimaryLocation") or ""]
        locs += [s.get("Name") for s in (r.get("secondaryLocations") or []) if s.get("Name")]
        out.append(job(ORG, rid, r.get("Title") or "",
                       f"{HOST}/hcmUI/CandidateExperience/en/sites/{SITE}/job/{rid}",
                       location="; ".join(l for l in locs if l),
                       grade=grade,
                       unit=r.get("Organization") or r.get("Department") or "",
                       posted=(r.get("PostedDate") or "")[:10],
                       deadline=(local_date(at, tz_of[cc]) if at and cc in tz_of else "")
                       or (r.get("PostingEndDate") or "")[:10],
                       deadline_at=at, description=desc))
    return out
