from scraper.common import workday

ORG = "IMF"


def fetch():
    return workday(ORG, "imf.wd5.myworkdayjobs.com", "imf", "IMF")
