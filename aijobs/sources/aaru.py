"""Aaru - Ashby public job board (jobs.ashbyhq.com/aaru). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Aaru"


def fetch():
    return roles(ORG, ashby(ORG, "aaru"))
