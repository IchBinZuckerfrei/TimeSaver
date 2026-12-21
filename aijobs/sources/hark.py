"""Hark - Greenhouse public job board (job-boards.greenhouse.io/hark). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Hark"


def fetch():
    return roles(ORG, greenhouse(ORG, "hark"))
