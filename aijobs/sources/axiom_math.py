"""Axiom Math - Ashby public job board (jobs.ashbyhq.com/axiommath). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Axiom Math"


def fetch():
    return roles(ORG, ashby(ORG, "axiommath"))
