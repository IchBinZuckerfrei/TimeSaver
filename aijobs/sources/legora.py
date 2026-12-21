"""Legora - Ashby public job board (jobs.ashbyhq.com/legora). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Legora"


def fetch():
    return roles(ORG, ashby(ORG, "legora"))
