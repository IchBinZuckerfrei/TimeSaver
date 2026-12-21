"""LatchBio - Ashby public job board (jobs.ashbyhq.com/latchbio). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "LatchBio"


def fetch():
    return roles(ORG, ashby(ORG, "latchbio"))
