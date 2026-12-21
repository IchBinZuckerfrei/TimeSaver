"""Isomorphic Labs - Greenhouse public job board (job-boards.greenhouse.io/isomorphiclabs). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Isomorphic Labs"


def fetch():
    return roles(ORG, greenhouse(ORG, "isomorphiclabs"))
