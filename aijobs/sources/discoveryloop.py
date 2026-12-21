"""DiscoveryLoop - Ashby public job board (jobs.ashbyhq.com/Discovery-Loop). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "DiscoveryLoop"


def fetch():
    return roles(ORG, ashby(ORG, "Discovery-Loop"))
