"""Inception Labs - Gem public job board (jobs.gem.com/inception). Watch list."""
from aijobs.boards import gem
from scraper.boards import roles

ORG = "Inception Labs"


def fetch():
    return roles(ORG, gem(ORG, "inception"))
