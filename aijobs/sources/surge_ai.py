"""Surge AI - Ashby public job board (jobs.ashbyhq.com/surge-ai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Surge AI"


def fetch():
    return roles(ORG, ashby(ORG, "surge-ai"))
