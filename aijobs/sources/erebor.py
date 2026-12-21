"""Erebor - bank; Ashby public job board (jobs.ashbyhq.com/erebor; no openings when added). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Erebor"


def fetch():
    return roles(ORG, ashby(ORG, "erebor"))
