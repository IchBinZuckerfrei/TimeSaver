"""World Economic Forum - Workday (weforum.wd3.myworkdayjobs.com / Forum_Careers)."""
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "WEF"


def fetch():
    return workday(ORG, "weforum.wd3.myworkdayjobs.com", "weforum", "Forum_Careers")
