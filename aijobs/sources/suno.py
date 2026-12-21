"""Suno - Ashby public job board (jobs.ashbyhq.com/suno). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Suno"


def fetch():
    return roles(ORG, ashby(ORG, "suno"))
