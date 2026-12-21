"""Stability AI - Greenhouse public job board (job-boards.greenhouse.io/stabilityai). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Stability AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "stabilityai"))
