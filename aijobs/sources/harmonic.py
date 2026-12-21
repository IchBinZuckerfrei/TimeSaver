"""Harmonic - Ashby public job board (jobs.ashbyhq.com/harmonic). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Harmonic"


def fetch():
    return roles(ORG, ashby(ORG, "harmonic"))
