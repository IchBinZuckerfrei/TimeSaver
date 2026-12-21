"""Superhuman - formerly Grammarly; Ashby public job board (board name
"Superhuman Platform Inc", behind superhuman.com/company/careers/jobs). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Superhuman"


def fetch():
    return roles(ORG, ashby(ORG, "Superhuman Platform Inc"))
