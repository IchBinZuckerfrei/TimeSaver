"""Hourly retry of the sources that failed, on both job tabs (the user's rule of 2026-12-28: a source
refused by a bot check or an error is tried again every hour, since the checks come and go).

launchd job local.job-tracker.retry (launchd/local.job-tracker.retry.plist) runs `python3 -m
scraper.retry` every hour. It skips while the daily run holds daily.LOCK. When docs/data/jobs.json
(国际组织) or docs/ai/data/jobs.json (Private Sector) marks sources as failing, it pulls, re-runs only
those (run.main(only=...): one list request each on a challenged host, which fails fast), and commits
and pushes a tab's data files when any of its sources came back; otherwise it puts them back as they
were. Claude reads only the returning sources' new postings, within RETRY_BUDGET for the whole run.
"""
import fcntl
import json
import pkgutil
import sys
from datetime import datetime

import aijobs.run
from aijobs import daily as ai_daily
from scraper import llm, run
from scraper.daily import FILES, LOCK, git, must, sync

RETRY_BUDGET = 200_000  # tokens per retry run, both tabs

# (tab, its run module, data files to commit); each run module has DATA, sources, org_of, main(only=)
TABS = [("国际组织", run, FILES), ("Private Sector", aijobs.run, ai_daily.FILES)]


def failing(mod) -> list:
    data = json.loads(mod.DATA.read_text()) if mod.DATA.exists() else {"sources": {}}
    return sorted(o for o, s in data["sources"].items() if not s.get("ok"))


def retry(tab, mod, files) -> bool:
    """Re-run the tab's failing sources; commit its files when any came back. True if committed."""
    orgs = failing(mod)
    if not orgs:
        return False
    names = sorted(m.name for m in pkgutil.iter_modules(mod.sources.__path__))
    if mod is run:
        run.load(names)
    only = [n for n in names if mod.org_of(n) in orgs]
    if not only:
        return False
    print(f"{tab}: retrying {', '.join(orgs)}")
    mod.main([], only=only)
    back = [o for o in orgs if o not in failing(mod)]
    if not back:
        git("checkout", "--", *files)  # nothing came back: no commit for new "checked" times
        print(f"{tab}: still failing")
        return False
    print(f"{tab}: back: {', '.join(back)}")
    must("add", *files)
    if git("diff", "--cached", "--quiet", "--", *files).returncode == 0:
        return False
    must("commit", "-m", f"Retry: {', '.join(back)} back", "--", *files)
    return True


def main(argv) -> None:
    push = "--no-push" not in argv
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return  # the daily run (or another retry) is on
        if not any(failing(mod) for _, mod, _ in TABS):
            return
        print(f"== {datetime.now():%Y-%m-%d %H:%M} retry")
        sync()
        llm.TOKEN_BUDGET = min(llm.TOKEN_BUDGET, RETRY_BUDGET)
        committed = False
        for tab, mod, files in TABS:
            try:
                committed |= retry(tab, mod, files)
            except Exception as e:  # one tab must not stop the other
                print(f"{tab}: retry failed: {type(e).__name__}: {e}")
                git("checkout", "--", *files)
        if committed:
            print(f"claude: {llm.spent():,} tokens")
            if push:
                must("push")
                print("pushed")


if __name__ == "__main__":
    main(sys.argv[1:])
