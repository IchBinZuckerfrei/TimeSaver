"""Zyphra - Ashby public job board (jobs.ashbyhq.com/zyphra). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Zyphra"


def fetch():
    return roles(ORG, ashby(ORG, "zyphra"))
