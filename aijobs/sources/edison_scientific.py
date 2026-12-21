"""Edison Scientific - spun out of FutureHouse; Ashby public job board
(jobs.ashbyhq.com/Edison%20Scientific). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Edison Scientific"


def fetch():
    return roles(ORG, ashby(ORG, "Edison Scientific"))
