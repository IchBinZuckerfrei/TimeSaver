"""Inflection AI - Greenhouse public job board (job-boards.greenhouse.io/inflectionai). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Inflection AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "inflectionai"))
