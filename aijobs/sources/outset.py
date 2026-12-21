"""Outset - Ashby public job board (jobs.ashbyhq.com/outset). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Outset"


def fetch():
    return roles(ORG, ashby(ORG, "outset"))
