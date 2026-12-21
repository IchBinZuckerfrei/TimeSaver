"""Nous Research - Ashby public job board (jobs.ashbyhq.com/nousresearch). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Nous Research"


def fetch():
    return roles(ORG, ashby(ORG, "nousresearch"))
