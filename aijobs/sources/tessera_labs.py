"""Tessera Labs - Ashby public job board (jobs.ashbyhq.com/tessera-labs). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Tessera Labs"


def fetch():
    return roles(ORG, ashby(ORG, "tessera-labs"))
