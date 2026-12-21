"""Harvey - Ashby public job board (jobs.ashbyhq.com/harvey). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Harvey"


def fetch():
    return roles(ORG, ashby(ORG, "harvey"))
