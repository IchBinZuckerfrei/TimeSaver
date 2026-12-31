"""Salesforce - Workday (salesforce.wd12.myworkdayjobs.com, site External_Career_Site), the system
behind careers.salesforce.com. Descriptions come from the Workday posting JSON."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "Salesforce"


def fetch():
    return roles(ORG, workday(ORG, "salesforce.wd12.myworkdayjobs.com", "salesforce", "External_Career_Site"))
