"""River AI - Greenhouse public job board (job-boards.greenhouse.io/riverai). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "River AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "riverai"))
