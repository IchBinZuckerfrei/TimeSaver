"""Anthropic - Greenhouse public job board API (board: anthropic), with full descriptions."""
from scraper.boards import greenhouse, roles

ORG = "Anthropic"


def fetch():
    return roles(ORG, greenhouse(ORG, "anthropic"))
