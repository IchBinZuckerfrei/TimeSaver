"""Imbue - Greenhouse public job board (job-boards.greenhouse.io/imbue). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Imbue"


def fetch():
    return roles(ORG, greenhouse(ORG, "imbue"))
