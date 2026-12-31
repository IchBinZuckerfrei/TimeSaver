"""Robinhood - Greenhouse public job board (careers.robinhood.com/openings embeds it). Private sector."""
from scraper.boards import greenhouse, roles

ORG = "Robinhood"


def fetch():
    return roles(ORG, greenhouse(ORG, "robinhood"))
