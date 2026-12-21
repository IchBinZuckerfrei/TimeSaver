"""Genesis AI - Ashby public job board (jobs.ashbyhq.com/genesis). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Genesis AI"


def fetch():
    return roles(ORG, ashby(ORG, "genesis"))
