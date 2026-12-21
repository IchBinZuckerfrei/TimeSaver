"""Rogo - Ashby public job board (jobs.ashbyhq.com/rogo). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Rogo"


def fetch():
    return roles(ORG, ashby(ORG, "rogo"))
