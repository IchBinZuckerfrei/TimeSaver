"""Lyft - Greenhouse public job board (lyft.com/careers is fed by it). Private sector."""
from scraper.boards import greenhouse, roles

ORG = "Lyft"


def fetch():
    return roles(ORG, greenhouse(ORG, "lyft"))
