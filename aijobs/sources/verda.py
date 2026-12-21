"""Verda - Ashby public job board (jobs.ashbyhq.com/verda). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Verda"


def fetch():
    return roles(ORG, ashby(ORG, "verda"))
