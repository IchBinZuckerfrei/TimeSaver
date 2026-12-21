"""Runway - Ashby public job board (jobs.ashbyhq.com/runway-ml). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Runway"


def fetch():
    return roles(ORG, ashby(ORG, "runway-ml"))
