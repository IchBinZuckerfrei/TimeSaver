"""Recursive Superintelligence - Ashby public job board (jobs.ashbyhq.com/recursive-superintelligence). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Recursive Superintelligence"


def fetch():
    return roles(ORG, ashby(ORG, "recursive-superintelligence"))
