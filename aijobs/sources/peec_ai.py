"""Peec AI - Ashby public job board (jobs.ashbyhq.com/peec). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Peec AI"


def fetch():
    return roles(ORG, ashby(ORG, "peec"))
