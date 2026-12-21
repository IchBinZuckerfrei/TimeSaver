"""Deel - Deel's own ATS (jobs.deel.com/deel, the list behind deel.com/careers; the Ashby
board "deel" is empty). Watch list."""
from aijobs.boards import deel_ats
from scraper.boards import roles

ORG = "Deel"
ORGANIZATION = "a791b0d2-a87a-4e81-89c8-36908f7bd193"
BOARD = "3fbd72bf-26a6-4077-8a16-e1fa9c890f70"


def fetch():
    return roles(ORG, deel_ats(ORG, ORGANIZATION, BOARD, "deel"))
