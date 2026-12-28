"""Amazon (incl. AWS) - amazon.jobs search JSON (search.json, up to 100 results a request).

Every opening is read (the user's rule since 2026-12-27: big tech is no longer limited to AI roles).
The search pages no further than 10,000 results (~20,400 openings), so it is read one business
category at a time (the business_category facet gives their slugs; the largest, aws, has ~6,600);
a posting found in two categories is kept once. Each result carries the full description and
qualifications."""
import json

from scraper.common import get, iso_date, job

ORG = "Amazon"
API = "https://www.amazon.jobs/en/search.json"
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


def _categories() -> list:
    """Business-category slugs from the search facets."""
    d = get(API, params=[("base_query", ""), ("result_limit", 1), ("facets[]", "business_category")]).json()
    facet = (d.get("facets") or {}).get("business_category_facet") or []
    cats = [k for v in facet for k in (v.keys() if isinstance(v, dict) else [v])]
    if not cats:
        raise RuntimeError("amazon.jobs returned no business categories")
    return cats


def fetch():
    out, seen = [], set()
    for cat in _categories():
        posts = _query({"base_query": "", "business_category[]": cat})
        if len(posts) >= 10000:
            print("Amazon: business category %s hit the 10,000-result cap; some postings are missed" % cat)
        for p in posts:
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
