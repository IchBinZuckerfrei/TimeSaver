"""Emulate - world models; Ashby public job board (jobs.ashbyhq.com/emulate; no openings
when added). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Emulate"


def fetch():
    return roles(ORG, ashby(ORG, "emulate"))
