"""Perplexity - Ashby public job board (jobs.ashbyhq.com/perplexity). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Perplexity"


def fetch():
    return roles(ORG, ashby(ORG, "perplexity"))
