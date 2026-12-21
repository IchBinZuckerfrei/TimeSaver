"""Taste Labs - Ashby public job board (jobs.ashbyhq.com/taste-labs). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Taste Labs"


def fetch():
    return roles(ORG, ashby(ORG, "taste-labs"))
