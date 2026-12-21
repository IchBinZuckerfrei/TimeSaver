"""Merge Labs - brain-computer interfaces; Ashby public job board
(jobs.ashbyhq.com/Merge%20Labs). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Merge Labs"


def fetch():
    return roles(ORG, ashby(ORG, "Merge Labs"))
