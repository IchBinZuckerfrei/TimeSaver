"""RMI (Rocky Mountain Institute) - Workday (rockymountain.wd1.myworkdayjobs.com, site RMI).

rmi.org/about/careers links its "Open positions" to this Workday site. The list has no
closing date; descriptions come from the Workday posting JSON."""
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "RMI"


def fetch():
    return workday(ORG, "rockymountain.wd1.myworkdayjobs.com", "rockymountain", "RMI")
