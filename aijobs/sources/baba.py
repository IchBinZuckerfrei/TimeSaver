"""Baba - Ashby public job board (jobs.ashbyhq.com/baba). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Baba"


def fetch():
    return roles(ORG, ashby(ORG, "baba"))
