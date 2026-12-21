"""Embo - Ashby public job board (jobs.ashbyhq.com/embo). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Embo"


def fetch():
    return roles(ORG, ashby(ORG, "embo"))
