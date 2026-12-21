"""Ineffable Intelligence - Ashby public job board (jobs.ashbyhq.com/ineffable). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Ineffable Intelligence"


def fetch():
    return roles(ORG, ashby(ORG, "ineffable"))
