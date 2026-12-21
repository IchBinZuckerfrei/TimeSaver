"""Mistral AI - Ashby public job board (jobs.ashbyhq.com/mistral.ai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Mistral AI"


def fetch():
    return roles(ORG, ashby(ORG, "mistral.ai"))
