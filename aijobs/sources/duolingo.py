"""Duolingo - Greenhouse public job board (boards-api.greenhouse.io/v1/boards/duolingo), the system behind
careers.duolingo.com. Watch list (private sector)."""
from scraper.boards import greenhouse, roles

ORG = "Duolingo"


def fetch():
    return roles(ORG, greenhouse(ORG, "duolingo"))
