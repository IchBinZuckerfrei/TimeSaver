"""RAND - Workday (rand.wd5.myworkdayjobs.com, site External_Career_Site), linked from rand.org/jobs.html.
Read through scraper.common.workday; descriptions via workday_describe. No closing dates.

The list's first bullet is the worker type ("Regular"), which workday() uses as the id, so every
posting would share one id: the id is rebuilt from the requisition number in the URL (..._R3645)."""
import re

from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "RAND"


def fetch():
    jobs = workday(ORG, "rand.wd5.myworkdayjobs.com", "rand", "External_Career_Site")
    for j in jobs:
        m = re.search(r"_(R\d+)(?:-\d+)?$", j["url"])
        if m:
            j["id"] = "%s:%s" % (ORG, m.group(1))
    return roles(ORG, jobs)
