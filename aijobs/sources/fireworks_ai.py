"""Fireworks AI - Ashby public job board (jobs.ashbyhq.com/fireworks). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Fireworks AI"


def fetch():
    return roles(ORG, ashby(ORG, "fireworks"))
