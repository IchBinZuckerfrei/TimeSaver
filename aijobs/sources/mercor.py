"""Mercor - Ashby public job board (jobs.ashbyhq.com/mercor). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Mercor"


def fetch():
    return roles(ORG, ashby(ORG, "mercor"))
