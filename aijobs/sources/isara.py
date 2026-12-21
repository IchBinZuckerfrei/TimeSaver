"""Isara - Isara Laboratories; Ashby public job board (jobs.ashbyhq.com/isara; no openings when
added). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Isara"


def fetch():
    return roles(ORG, ashby(ORG, "isara"))
