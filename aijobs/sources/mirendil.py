"""Mirendil - Ashby public job board (jobs.ashbyhq.com/mirendil). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Mirendil"


def fetch():
    return roles(ORG, ashby(ORG, "mirendil"))
