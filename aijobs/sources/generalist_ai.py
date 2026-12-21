"""Generalist AI - Ashby public job board (jobs.ashbyhq.com/generalist). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Generalist AI"


def fetch():
    return roles(ORG, ashby(ORG, "generalist"))
