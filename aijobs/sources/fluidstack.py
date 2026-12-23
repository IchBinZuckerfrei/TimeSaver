"""Fluidstack - AI cloud (neocloud); Ashby public job board (jobs.ashbyhq.com/fluidstack).
Watch list. fluidstack.io/careers answers 429 to automated requests; the board is read instead."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Fluidstack"


def fetch():
    return roles(ORG, ashby(ORG, "fluidstack"))
