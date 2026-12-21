"""AI tab: run every source in aijobs/sources/, keep the AI roles that are not software
engineering (aijobs/roles.py), merge into docs/ai/data/jobs.json. Same flow as scraper/run.py.

    python -m aijobs.run                     # all sources
    python -m aijobs.run openai apple        # only these modules (for testing; prints, doesn't save)
"""
import importlib
import json
import pkgutil
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from aijobs import details, roles, sources, translate

RETRY_PAUSE = 90  # seconds
DATA = Path(__file__).resolve().parent.parent / "docs" / "ai" / "data" / "jobs.json"


DESCRIBERS = {}  # org -> the source module's describe(job), if it has one
FETCHED = {}     # org -> postings on the board before roles.select()


def run_source(name):
    mod = importlib.import_module(f"aijobs.sources.{name}")
    DESCRIBERS[mod.ORG] = getattr(mod, "describe", None)
    try:
        fetched = mod.fetch()
        jobs = roles.select(mod.ORG, fetched)
        FETCHED[mod.ORG] = len(fetched)
        return name, mod.ORG, jobs, None
    except Exception as e:  # one broken site must not break the rest
        traceback.print_exc()
        return name, mod.ORG, [], f"{type(e).__name__}: {e}"[:300]


def main(argv):
    names = argv or sorted(m.name for m in pkgutil.iter_modules(sources.__path__))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run_source, names))

    # rate limits (HTTP 429) and flaky WAFs often clear after a short pause
    failed = [i for i, r in enumerate(results) if r[3] is not None]
    if failed and not argv:
        time.sleep(RETRY_PAUSE)
        for i in failed:
            print(f"retrying {results[i][0]}")
            results[i] = run_source(results[i][0])

    if argv:  # test mode
        for name, org, jobs, err in results:
            print(f"== {org} ({name}): {len(jobs)} AI roles of {FETCHED.get(org, 0)}, error={err}")
            for j in jobs[:5]:
                j = dict(j, description=(j.get("description") or "")[:80])
                print("  ", json.dumps(j, ensure_ascii=False))
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    old = json.loads(DATA.read_text()) if DATA.exists() else {"jobs": [], "sources": {}}
    prev = {j["id"]: j for j in old["jobs"]}

    jobs, status = [], {}
    for name, org, fetched, err in results:
        status[org] = {"ok": err is None, "error": err, "count": len(fetched),
                       "fetched": FETCHED.get(org, 0), "checked": now,
                       "last_ok": now if err is None else old["sources"].get(org, {}).get("last_ok")}
        if err is not None:
            # keep last known postings for a failing source instead of dropping them
            jobs += [j for j in old["jobs"] if j["org"] == org]
            continue
        seen = set()
        for j in fetched:
            if j["id"] in seen:
                continue
            seen.add(j["id"])
            j["first_seen"] = prev.get(j["id"], {}).get("first_seen", now)
            jobs.append(j)

    jobs.sort(key=lambda j: j["first_seen"], reverse=True)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    zh = translate.update(j["title"] for j in jobs)
    extra = details.update(jobs, DESCRIBERS)
    for j in jobs:
        j["title_zh"] = zh.get(j["title"], "")
        details.merge(j, extra.get(j["id"], {}))
    # postings whose JD requires a PhD are left out (the caches above keep them, so they are not read
    # again); a posting not read yet stays until its degree requirement is known
    phd = [j for j in jobs if roles.phd_required(j.get("degree", ""))]
    jobs = [j for j in jobs if not roles.phd_required(j.get("degree", ""))]
    for org, s in status.items():
        s["phd"] = sum(1 for j in phd if j["org"] == org)
    DATA.write_text(json.dumps({"updated": now, "sources": status, "jobs": jobs},
                               ensure_ascii=False, indent=1))
    print(f"{len(jobs)} jobs ({len(phd)} requiring a PhD left out); "
          f"failing: {[o for o, s in status.items() if not s['ok']]}")


if __name__ == "__main__":
    main(sys.argv[1:])
