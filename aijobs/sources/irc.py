"""International Rescue Committee (IRC) - Workday (theirc.wd1.myworkdayjobs.com, site External_Careers).

careers.rescue.org (and rescue.org/careers) redirect to a marketing site whose "Search" links go
to this Workday site. Large: many field posts (Syria, Kenya, Ethiopia, DRC, ...). The list has no
closing date; descriptions come from the Workday posting JSON."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "IRC"


def fetch():
    return roles(ORG, workday(ORG, "theirc.wd1.myworkdayjobs.com", "theirc", "External_Careers"))
