"""Rhoda AI - Ashby public job board (jobs.ashbyhq.com/rhoda-ai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Rhoda AI"


def fetch():
    return roles(ORG, ashby(ORG, "rhoda-ai"))
