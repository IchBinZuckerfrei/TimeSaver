"""Periodic Labs - Ashby public job board (jobs.ashbyhq.com/periodic-labs). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Periodic Labs"


def fetch():
    return roles(ORG, ashby(ORG, "periodic-labs"))
