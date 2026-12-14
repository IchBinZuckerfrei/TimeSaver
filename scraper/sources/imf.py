from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "IMF"


def fetch():
    return workday(ORG, "imf.wd5.myworkdayjobs.com", "imf", "IMF")
