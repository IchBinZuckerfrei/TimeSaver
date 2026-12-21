"""Thinking Machines Lab - Ashby public job board (jobs.ashbyhq.com/thinkingmachines). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Thinking Machines Lab"


def fetch():
    return roles(ORG, ashby(ORG, "thinkingmachines"))
