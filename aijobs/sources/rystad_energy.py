"""Rystad Energy - energy research and analytics; Scalis job board (rystadenergy.scalis.ai/jobs,
linked from rystadenergy.com/career). Its older Workable board (apply.workable.com/rystad-energy)
lists only some of the postings. Watch list."""
from aijobs.boards import scalis
from scraper.boards import roles

ORG = "Rystad Energy"


def fetch():
    return roles(ORG, scalis(ORG, "rystadenergy.scalis.ai"))
