"""Aire - Ashby public job board (jobs.ashbyhq.com/aire). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Aire"


def fetch():
    return roles(ORG, ashby(ORG, "aire"))
