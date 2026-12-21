"""Basecamp Research - Ashby public job board (jobs.ashbyhq.com/basecamp-research). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Basecamp Research"


def fetch():
    return roles(ORG, ashby(ORG, "basecamp-research"))
