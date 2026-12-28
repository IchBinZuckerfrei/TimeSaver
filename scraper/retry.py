"""Hourly retry of the 国际组织 sources that failed (the user's rule of 2026-12-28: a source refused by
a bot check or an error is tried again every hour, since the checks come and go).

launchd job local.job-tracker.retry (launchd/local.job-tracker.retry.plist) runs `python3 -m
scraper.retry` every hour. It skips while the daily run holds daily.LOCK. When docs/data/jobs.json
marks sources as failing, it pulls, re-runs only those (run.main(only=...): one list request each
on a challenged host, which fails fast), and commits and pushes the data files when any came back;
otherwise it puts the files back as they were. Claude reads only the returning sources' new postings,
within RETRY_BUDGET.
"""
import fcntl
import json
import sys
from datetime import datetime

from scraper import llm, run
from scraper.daily import FILES, LOCK, git, must, sync

RETRY_BUDGET = 200_000  # tokens per retry run


def failing() -> list:
    data = json.loads(run.DATA.read_text()) if run.DATA.exists() else {"sources": {}}
    return sorted(o for o, s in data["sources"].items() if not s.get("ok"))


def main(argv) -> None:
    push = "--no-push" not in argv
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return  # the daily run (or another retry) is on
        orgs = failing()
        if not orgs:
            return
        print(f"== {datetime.now():%Y-%m-%d %H:%M} retry: {', '.join(orgs)}")
        sync()
        orgs = failing()  # as of the merged data
        names = sorted(m.name for m in run.pkgutil.iter_modules(run.sources.__path__))
        run.load(names)
        only = [n for n in names if run.org_of(n) in orgs]
        if not only:
            return
        llm.TOKEN_BUDGET = min(llm.TOKEN_BUDGET, RETRY_BUDGET)
        run.main([], only=only)
        back = [o for o in orgs if o not in failing()]
        if not back:
            git("checkout", "--", *FILES)  # nothing came back: no commit for new "checked" times
            print("still failing")
            return
        print(f"back: {', '.join(back)}; claude: {llm.spent():,} tokens")
        must("add", *FILES)
        if git("diff", "--cached", "--quiet", "--", *FILES).returncode == 0:
            print("no data changes")
            return
        must("commit", "-m", f"Retry: {', '.join(back)} back", "--", *FILES)
        if push:
            must("push")
            print("pushed")


if __name__ == "__main__":
    main(sys.argv[1:])
