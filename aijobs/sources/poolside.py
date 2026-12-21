"""Poolside - Ashby public job board (jobs.ashbyhq.com/poolside). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Poolside"


def fetch():
    return roles(ORG, ashby(ORG, "poolside"))
