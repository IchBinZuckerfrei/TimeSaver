"""World Economic Forum - Workday (weforum.wd3.myworkdayjobs.com / Forum_Careers)."""
from scraper.common import workday

ORG = "WEF"


def fetch():
    return workday(ORG, "weforum.wd3.myworkdayjobs.com", "weforum", "Forum_Careers")
