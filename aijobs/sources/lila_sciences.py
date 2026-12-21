"""Lila Sciences - Greenhouse public job board (job-boards.greenhouse.io/lilasciences). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Lila Sciences"


def fetch():
    return roles(ORG, greenhouse(ORG, "lilasciences"))
