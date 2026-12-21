"""Cartesia - Ashby public job board (jobs.ashbyhq.com/cartesia). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Cartesia"


def fetch():
    return roles(ORG, ashby(ORG, "cartesia"))
