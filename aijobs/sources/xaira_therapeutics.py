"""Xaira Therapeutics - Greenhouse public job board (job-boards.greenhouse.io/xairatherapeutics). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Xaira Therapeutics"


def fetch():
    return roles(ORG, greenhouse(ORG, "xairatherapeutics"))
