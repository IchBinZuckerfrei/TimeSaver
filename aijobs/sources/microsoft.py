"""Microsoft - Eightfold careers site apply.careers.microsoft.com ("PCSX" JSON API).

The search returns 10 positions per request whatever page size is asked for. Of ~2,000 open jobs
q=AI matches ~1,850, so every page is read and scraper/roles.py picks the AI roles.
describe() reads the position details (full description HTML)."""
from datetime import datetime, timezone

from scraper.common import get, job, pmap

ORG = "Microsoft"
API = "https://apply.careers.microsoft.com/api/pcsx/"
SITE = "https://apply.careers.microsoft.com/careers/job/"
PER_PAGE = 10


def _search(start: int) -> dict:
    return get(API + "search", params={"domain": "microsoft.com", "query": "", "location": "",
                                       "start": start, "sort_by": "timestamp"}).json()["data"]


def fetch():
    first = _search(0)
    total = first.get("count") or 0
    pages = [first] + pmap(_search, range(PER_PAGE, total, PER_PAGE), workers=2)  # 429s with more
    out, seen = [], set()
    for d in pages:
        for p in d.get("positions") or []:
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            ts = p.get("postedTs") or p.get("creationTs")
            out.append(job(ORG, str(p["id"]), p.get("name", ""), SITE + str(p["id"]),
                           location="; ".join(p.get("locations") or []),
                           unit=p.get("department") or "",
                           posted=datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d") if ts else ""))
    if len(out) < 0.9 * total:
        raise RuntimeError("read %d of %d jobs" % (len(out), total))
    return out


def describe(j: dict) -> str:
    pid = j["url"].rsplit("/", 1)[-1]
    d = get(API + "position_details", params={"domain": "microsoft.com", "position_id": pid,
                                              "hl": "en"}).json()["data"]
    return d.get("jobDescription") or ""
