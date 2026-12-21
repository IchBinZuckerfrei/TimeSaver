"""NewLimit - Greenhouse public job board (job-boards.greenhouse.io/newlimit). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "NewLimit"


def fetch():
    return roles(ORG, greenhouse(ORG, "newlimit"))
