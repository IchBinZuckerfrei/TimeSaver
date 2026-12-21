"""Cohere - Ashby public job board (jobs.ashbyhq.com/cohere). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Cohere"


def fetch():
    return roles(ORG, ashby(ORG, "cohere"))
