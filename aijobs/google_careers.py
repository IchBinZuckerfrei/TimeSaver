"""Google Careers (google.com/about/careers/applications): every open Google job, read once per
run and shared by sources/google.py and sources/deepmind.py.

The results page is server-rendered: its AF_initDataCallback 'ds:1' blob holds 20 postings a page
with the full description, so no describe() is needed. A query also matches descriptions (q=AI
returns ~1,900 of ~2,700 jobs), so the whole board is read and scraper/roles.py picks the AI roles.
Posting array (index: field): 0 id, 1 title, 3 responsibilities, 4 qualifications, 7 company
(Google, YouTube, DeepMind, ...), 9 locations, 10 about the job, 12 created [s, ns],
20 level (1 Early, 2 Mid, 3 Advanced, 4 Director+, 5 Intern & Apprentice)."""
import json
import re
import threading
from datetime import datetime, timezone

from scraper.common import get, job, pmap

BASE = "https://www.google.com/about/careers/applications/jobs/results"
PER_PAGE = 20
LEVELS = {1: "Early", 2: "Mid", 3: "Advanced", 4: "Director+", 5: "Intern & Apprentice"}
DATA = re.compile(r"AF_initDataCallback\(\{key: 'ds:1'.*?data:(.*?), sideChannel: \{\}\}\);</script>",
                  re.S)
_lock = threading.Lock()
_cache = {}


def _page(n: int) -> list:
    m = DATA.search(get(BASE, params={"page": n}).text)
    if not m:
        raise RuntimeError("no job data on results page %d" % n)
    return json.loads(m.group(1))


def _at(p: list, i: int):
    """Field i of a posting array; the arrays are shorter when trailing fields are empty."""
    return p[i] if len(p) > i else None


def _html(field) -> str:
    return field[1] if isinstance(field, list) and len(field) > 1 and field[1] else ""


def all_postings() -> list:
    """Raw posting arrays for every open job (cached for the run)."""
    with _lock:
        if "list" not in _cache:
            first = _page(1)
            total = first[2] or 0
            pages = [first] + pmap(_page, range(2, -(-total // PER_PAGE) + 1), workers=4)
            rows, seen = [], set()
            for d in pages:
                for p in d[0] or []:
                    if p[0] not in seen:
                        seen.add(p[0])
                        rows.append(p)
            if len(rows) < 0.9 * total:
                raise RuntimeError("read %d of %d jobs" % (len(rows), total))
            _cache["list"] = rows
        return _cache["list"]


def jobs(org: str, want) -> list:
    """job() dicts for postings whose company passes want(company)."""
    out = []
    for p in all_postings():
        company = _at(p, 7) or "Google"
        if not want(company):
            continue
        created = (_at(p, 12) or [None])[0]
        posted = datetime.fromtimestamp(created, timezone.utc).strftime("%Y-%m-%d") if created else ""
        out.append(job(org, p[0], p[1], "%s/%s" % (BASE, p[0]),
                       location="; ".join(l[0] for l in (_at(p, 9) or []) if l and l[0]),
                       grade=LEVELS.get(_at(p, 20), ""),
                       unit="" if company in ("Google", "DeepMind") else company,
                       posted=posted,
                       description="\n".join(x for x in (_html(_at(p, 10)), _html(_at(p, 3)),
                                                         _html(_at(p, 4))) if x)))
    return out
