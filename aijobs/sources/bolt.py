"""Bolt - Greenhouse public job board (job-boards.greenhouse.io/stackblitz). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Bolt"


def fetch():
    return roles(ORG, greenhouse(ORG, "stackblitz"))
