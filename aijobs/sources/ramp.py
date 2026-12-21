"""Ramp - Ashby public job board (jobs.ashbyhq.com/ramp). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Ramp"


def fetch():
    return roles(ORG, ashby(ORG, "ramp"))
