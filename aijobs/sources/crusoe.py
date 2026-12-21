"""Crusoe - Ashby public job board (jobs.ashbyhq.com/crusoe). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Crusoe"


def fetch():
    return roles(ORG, ashby(ORG, "crusoe"))
