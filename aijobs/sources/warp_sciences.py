"""Warp Sciences - Ashby public job board (jobs.ashbyhq.com/warp-sciences). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Warp Sciences"


def fetch():
    return roles(ORG, ashby(ORG, "warp-sciences"))
