"""Panthalassa - Greenhouse public job board (job-boards.greenhouse.io/panthalassa). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Panthalassa"


def fetch():
    return roles(ORG, greenhouse(ORG, "panthalassa"))
