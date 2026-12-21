"""Scaled Cognition - Ashby public job board (jobs.ashbyhq.com/scaled-cognition). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Scaled Cognition"


def fetch():
    return roles(ORG, ashby(ORG, "scaled-cognition"))
