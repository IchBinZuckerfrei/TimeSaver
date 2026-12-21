"""Cognition - Ashby public job board (jobs.ashbyhq.com/cognition). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Cognition"


def fetch():
    return roles(ORG, ashby(ORG, "cognition"))
