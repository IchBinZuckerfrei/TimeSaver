"""Midjourney - Ashby public job board (jobs.ashbyhq.com/midjourney). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Midjourney"


def fetch():
    return roles(ORG, ashby(ORG, "midjourney"))
