"""Goodfire - Greenhouse public job board (job-boards.greenhouse.io/goodfire). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Goodfire"


def fetch():
    return roles(ORG, greenhouse(ORG, "goodfire"))
