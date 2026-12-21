"""Forus - Ashby public job board (jobs.ashbyhq.com/forus). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Forus"


def fetch():
    return roles(ORG, ashby(ORG, "forus"))
