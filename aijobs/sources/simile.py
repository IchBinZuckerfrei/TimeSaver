"""Simile - Ashby public job board (jobs.ashbyhq.com/simile). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Simile"


def fetch():
    return roles(ORG, ashby(ORG, "simile"))
