"""Rystad Energy - energy research and analytics; Workable (apply.workable.com/rystad-energy).
Watch list: not an AI company, so only postings naming AI in the title or team are kept."""
from scraper.boards import roles
from scraper.common import workable

ORG = "Rystad Energy"


def fetch():
    return roles(ORG, workable(ORG, "rystad-energy"))
