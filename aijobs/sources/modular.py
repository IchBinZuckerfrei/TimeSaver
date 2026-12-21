"""Modular - Gem public job board (jobs.gem.com/modular). Watch list."""
from aijobs.boards import gem
from scraper.boards import roles

ORG = "Modular"


def fetch():
    return roles(ORG, gem(ORG, "modular"))
