"""College Board - Workday (collegeboard.wd1.myworkdayjobs.com, site Careers), linked from
careers.collegeboard.org (the /jobs path itself is a 404). Descriptions from the Workday JSON."""
from scraper.common import workday, workday_describe as describe  # noqa: F401
from scraper.boards import roles

ORG = "College Board"


def fetch():
    return roles(ORG, workday(ORG, "collegeboard.wd1.myworkdayjobs.com", "collegeboard", "Careers"))
