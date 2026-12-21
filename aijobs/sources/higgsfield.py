"""Higgsfield - Ashby public job board (jobs.ashbyhq.com/higgsfieldai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Higgsfield"


def fetch():
    return roles(ORG, ashby(ORG, "higgsfieldai"))
