"""Humans& - Ashby public job board (jobs.ashbyhq.com/humans-and). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Humans&"


def fetch():
    return roles(ORG, ashby(ORG, "humans-and"))
