"""Skild AI - Greenhouse public job board (board token skildai-careers, from the JS of
skild.ai/career). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Skild AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "skildai-careers"))
