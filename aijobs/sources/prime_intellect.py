"""Prime Intellect - Ashby public job board (jobs.ashbyhq.com/primeintellect). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Prime Intellect"


def fetch():
    return roles(ORG, ashby(ORG, "primeintellect"))
