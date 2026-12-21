"""Reflection AI - Ashby public job board (jobs.ashbyhq.com/reflectionai). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Reflection AI"


def fetch():
    return roles(ORG, ashby(ORG, "reflectionai"))
