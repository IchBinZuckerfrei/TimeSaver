"""Inherent - Ashby public job board (jobs.ashbyhq.com/inherent). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Inherent"


def fetch():
    return roles(ORG, ashby(ORG, "inherent"))
