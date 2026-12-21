"""Ripple - Greenhouse public job board (job-boards.greenhouse.io/ripple). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Ripple"


def fetch():
    return roles(ORG, greenhouse(ORG, "ripple"))
