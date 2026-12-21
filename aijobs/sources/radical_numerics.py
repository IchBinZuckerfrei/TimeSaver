"""Radical Numerics - Ashby public job board (jobs.ashbyhq.com/radical-numerics). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Radical Numerics"


def fetch():
    return roles(ORG, ashby(ORG, "radical-numerics"))
