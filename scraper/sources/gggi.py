"""GGGI - Greenhouse public job board API (board token: globalgreengrowthinstitute)."""
from scraper.common import session, job, iso_date, TIMEOUT

ORG = "GGGI"
API = "https://boards-api.greenhouse.io/v1/boards/globalgreengrowthinstitute/jobs"


def fetch():
    # content=true is needed for departments; returns every published job (no pagination)
    r = session.get(API, params={"content": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        meta = {m.get("name"): m.get("value") for m in (j.get("metadata") or [])}
        kind = meta.get("Employment Type") or ""
        depts = ", ".join(d.get("name", "") for d in (j.get("departments") or []))
        out.append(job(ORG, str(j["id"]), j.get("title", ""), j.get("absolute_url", ""),
                       location=(j.get("location") or {}).get("name", ""),
                       grade=kind if isinstance(kind, str) else "",
                       unit=depts,
                       posted=iso_date(j.get("first_published") or ""),
                       deadline=iso_date(j.get("application_deadline") or "")))
    return out
