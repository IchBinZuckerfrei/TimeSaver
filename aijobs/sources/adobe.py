"""Adobe - Workday (adobe.wd5.myworkdayjobs.com, site external_experienced), the system behind
careers.adobe.com. The list has no closing dates; descriptions come from the Workday posting JSON."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "Adobe"


def fetch():
    return roles(ORG, workday(ORG, "adobe.wd5.myworkdayjobs.com", "adobe", "external_experienced"))
