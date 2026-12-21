"""Kyutai - Homerun feed (kyutai.homerun.co). Watch list."""
from aijobs.boards import homerun
from scraper.boards import roles

ORG = "Kyutai"


def fetch():
    return roles(ORG, homerun(ORG, "kyutai"))
