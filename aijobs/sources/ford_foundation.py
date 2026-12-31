"""Ford Foundation - Workday (fordfoundation.wd1.myworkdayjobs.com, site FordFoundationCareerPage),
linked from fordfoundation.org/about/careers/. The list has no closing date; descriptions come from
the Workday posting JSON (describe)."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "Ford Foundation"


def fetch():
    return roles(ORG, workday(ORG, "fordfoundation.wd1.myworkdayjobs.com", "fordfoundation",
                              "FordFoundationCareerPage"))
