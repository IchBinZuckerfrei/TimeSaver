"""Reka - Ashby public job board (jobs.ashbyhq.com/reka). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Reka"


def fetch():
    return roles(ORG, ashby(ORG, "reka"))
