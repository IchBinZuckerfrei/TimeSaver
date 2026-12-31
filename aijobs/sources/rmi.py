"""RMI (Rocky Mountain Institute) - Workday (rockymountain.wd1.myworkdayjobs.com, site RMI).

rmi.org/about/careers links its "Open positions" to this Workday site. The list has no
closing date; descriptions come from the Workday posting JSON. Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "RMI"


def fetch():
    return roles(ORG, workday(ORG, "rockymountain.wd1.myworkdayjobs.com", "rockymountain", "RMI"))
