"""Amazon (incl. AWS) - amazon.jobs search JSON (search.json, up to 100 results a request).

Amazon has well over 10,000 openings and the search pages no further than 10,000, so only the
queries below are read (q=AI alone matches ~6,000, since most AWS descriptions mention it); their
union holds every AI-titled role, and scraper/roles.py filters the titles. Each result carries the
full description and qualifications."""
import json

from scraper.common import get, iso_date, job

ORG = "Amazon"
API = "https://www.amazon.jobs/en/search.json"
QUERIES = ({"base_query": "AI"}, {"base_query": "machine learning"},
           {"base_query": "", "category[]": "machine-learning-science"},
           {"base_query": "", "category[]": "research-science"})
PER_PAGE = 100


def _location(p: dict) -> str:
    names = []
    for raw in p.get("locations") or []:
        try:
            loc = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            continue
        name = loc.get("normalizedLocation") or loc.get("location") or ""
        if name and name not in names:
            names.append(name)
    return "; ".join(names) or p.get("normalized_location") or p.get("location") or ""


def _query(params: dict) -> list:
    out, offset, total = [], 0, None
    while total is None or offset < min(total, 10000):
        d = get(API, params=dict(params, result_limit=PER_PAGE, offset=offset, sort="recent")).json()
        total = d.get("hits") or 0
        batch = d.get("jobs") or []
        if not batch:
            break
        out += batch
        offset += len(batch)
    return out


def fetch():
    out, seen = [], set()
    for params in QUERIES:
        for p in _query(params):
            jid = p.get("id_icims") or p["id"]
            if jid in seen:
                continue
            seen.add(jid)
            out.append(job(ORG, jid, p.get("title", ""), "https://www.amazon.jobs" + p.get("job_path", ""),
                           location=_location(p),
                           unit=" · ".join(x for x in (p.get("company_name"), p.get("job_category")) if x),
                           posted=iso_date(p.get("posted_date") or ""),
                           description="\n\n".join(p.get(k) or "" for k in (
                               "description", "basic_qualifications", "preferred_qualifications"))))
    return out
