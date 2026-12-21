"""Subquadratic - SubQ, formerly Aldea; Ashby public job board (jobs.ashbyhq.com/subq). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Subquadratic"


def fetch():
    return roles(ORG, ashby(ORG, "subq"))
