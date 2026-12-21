"""Veeda AI - Ashby public job board (jobs.ashbyhq.com/veeda-ai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Veeda AI"


def fetch():
    return roles(ORG, ashby(ORG, "veeda-ai"))
