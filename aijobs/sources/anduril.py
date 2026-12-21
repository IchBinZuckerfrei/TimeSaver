"""Anduril - Greenhouse public job board (job-boards.greenhouse.io/andurilindustries). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Anduril"


def fetch():
    return roles(ORG, greenhouse(ORG, "andurilindustries"))
