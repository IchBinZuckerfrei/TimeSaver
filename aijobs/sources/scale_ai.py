"""Scale AI - Greenhouse public job board (job-boards.greenhouse.io/scaleai). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Scale AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "scaleai"))
