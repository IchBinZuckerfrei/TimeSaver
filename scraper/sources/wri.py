"""World Resources Institute - Workday (wri.wd501.myworkdayjobs.com, site WRI).

wri.org/careers/jobs lists the same requisitions (JR numbers) and links to this Workday site
to apply. The list has no closing date; descriptions come from the Workday posting JSON."""
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "WRI"


def fetch():
    return workday(ORG, "wri.wd501.myworkdayjobs.com", "wri", "WRI")
