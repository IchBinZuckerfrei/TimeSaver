"""The Global Fund to Fight AIDS, Tuberculosis and Malaria - Workday career site.

theglobalfund.org/en/careers links to theglobalfund.wd1.myworkdayjobs.com/External
(public Workday CXS job search, same adapter as IMF). Moved here from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go
(boards.roles), as on every Private Sector board."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "Global Fund"


def fetch():
    return roles(ORG, workday(ORG, "theglobalfund.wd1.myworkdayjobs.com", "theglobalfund", "External"))
