"""Typesafe - Ashby public job board (jobs.ashbyhq.com/typesafe-ai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Typesafe"


def fetch():
    return roles(ORG, ashby(ORG, "typesafe-ai"))
