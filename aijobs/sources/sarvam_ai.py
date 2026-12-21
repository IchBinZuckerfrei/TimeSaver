"""Sarvam AI - Ashby public job board (jobs.ashbyhq.com/sarvam). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Sarvam AI"


def fetch():
    return roles(ORG, ashby(ORG, "sarvam"))
