"""Odyssey - Ashby public job board (jobs.ashbyhq.com/odysseyml). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Odyssey"


def fetch():
    return roles(ORG, ashby(ORG, "odysseyml"))
