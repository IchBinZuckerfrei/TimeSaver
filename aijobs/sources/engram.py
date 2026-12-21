"""Engram - Ashby public job board (jobs.ashbyhq.com/engram). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Engram"


def fetch():
    return roles(ORG, ashby(ORG, "engram"))
