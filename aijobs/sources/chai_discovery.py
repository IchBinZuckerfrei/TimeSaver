"""Chai Discovery - Ashby public job board (jobs.ashbyhq.com/chaidiscovery). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Chai Discovery"


def fetch():
    return roles(ORG, ashby(ORG, "chaidiscovery"))
