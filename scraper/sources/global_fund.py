"""The Global Fund to Fight AIDS, Tuberculosis and Malaria - Workday career site.

theglobalfund.org/en/careers links to theglobalfund.wd1.myworkdayjobs.com/External
(public Workday CXS job search, same adapter as IMF)."""
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "Global Fund"


def fetch():
    return workday(ORG, "theglobalfund.wd1.myworkdayjobs.com", "theglobalfund", "External")
