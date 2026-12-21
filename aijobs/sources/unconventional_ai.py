"""Unconventional AI - Naveen Rao's AI compute company; Greenhouse public job board
(unconventionalinc, embedded in unconv.ai/careers). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Unconventional AI"


def fetch():
    return roles(ORG, greenhouse(ORG, "unconventionalinc"))
