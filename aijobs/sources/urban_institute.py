"""Urban Institute - Workday (urban.wd115.myworkdayjobs.com, site Urban-Careers).

urban.org/about/careers links to this Workday site to apply. The list has no closing date
or grade; descriptions come from the Workday posting JSON. Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "Urban Institute"


def fetch():
    return roles(ORG, workday(ORG, "urban.wd115.myworkdayjobs.com", "urban", "Urban-Careers"))
