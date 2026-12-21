"""Poetiq - Ashby public job board (jobs.ashbyhq.com/poetiq). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Poetiq"


def fetch():
    return roles(ORG, ashby(ORG, "poetiq"))
