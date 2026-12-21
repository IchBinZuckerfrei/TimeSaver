"""Baseten - Ashby public job board (jobs.ashbyhq.com/baseten). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Baseten"


def fetch():
    return roles(ORG, ashby(ORG, "baseten"))
