"""Arcee AI - Greenhouse public job board (job-boards.greenhouse.io/arceeai; no openings when
added). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Arcee AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "arceeai"))
