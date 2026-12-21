"""Wispr Flow - Ashby public job board (jobs.ashbyhq.com/wispr-flow). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Wispr Flow"


def fetch():
    return roles(ORG, ashby(ORG, "wispr-flow"))
