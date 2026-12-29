"""GGGI - Greenhouse public job board API (board token: globalgreengrowthinstitute).

application_deadline is a full timestamp with offset (e.g. 2026-12-31T08:00:00-05:00
= 22:00 KST), matching the ads' "submitted by 10:00 PM (KST) on the closing date";
deadline is its date in Seoul (HQ). Expressions of interest / talent pools stay, marked standing.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from scraper.boards import standing
from scraper.common import session, job, iso_date, instant, local_date, TIMEOUT

ORG = "GGGI"
API = "https://boards-api.greenhouse.io/v1/boards/globalgreengrowthinstitute/jobs"
TZ = "Asia/Seoul"


def fetch():
    # content=true is needed for departments; returns every published job (no pagination)
    r = session.get(API, params={"content": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        meta = {m.get("name"): m.get("value") for m in (j.get("metadata") or [])}
        kind = meta.get("Employment Type") or ""
        raw = j.get("application_deadline") or ""
        at = instant(raw)
        if at:  # express it in Seoul time, e.g. 2026-12-31T22:00:00+09:00
            at = datetime.fromisoformat(at).astimezone(ZoneInfo(TZ)).isoformat(timespec="seconds")
        depts = ", ".join(d.get("name", "") for d in (j.get("departments") or []))
        out.append(job(ORG, str(j["id"]), j.get("title", ""), j.get("absolute_url", ""),
                       location=(j.get("location") or {}).get("name", ""),
                       grade=kind if isinstance(kind, str) else "",
                       unit=depts,
                       posted=iso_date(j.get("first_published") or ""),
                       deadline=local_date(at, TZ) if at else iso_date(raw),
                       deadline_at=at))
    return standing(out)
