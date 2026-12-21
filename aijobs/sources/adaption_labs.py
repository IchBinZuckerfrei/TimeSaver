"""Adaption Labs - Ashby public job board (jobs.ashbyhq.com/adaption). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Adaption Labs"


def fetch():
    return roles(ORG, ashby(ORG, "adaption"))
