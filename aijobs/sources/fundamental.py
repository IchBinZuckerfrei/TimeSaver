"""Fundamental - Ashby public job board (jobs.ashbyhq.com/fundamental). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Fundamental"


def fetch():
    return roles(ORG, ashby(ORG, "fundamental"))
