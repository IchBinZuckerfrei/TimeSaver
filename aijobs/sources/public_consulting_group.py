"""Public Consulting Group (PCG) - Workday site pcg.wd1.myworkdayjobs.com/PCG_External_Careers
(publicconsultinggroup.com/careers links to it; careers.pcgus.com no longer resolves).
Workday CXS API via scraper.common.workday; the list has no closing date, descriptions come from
the posting JSON (workday_describe)."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "PCG"


def fetch():
    return roles(ORG, workday(ORG, "pcg.wd1.myworkdayjobs.com", "pcg", "PCG_External_Careers"))
