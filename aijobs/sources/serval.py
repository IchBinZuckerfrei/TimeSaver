"""Serval - Ashby public job board (jobs.ashbyhq.com/serval). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Serval"


def fetch():
    return roles(ORG, ashby(ORG, "serval"))
