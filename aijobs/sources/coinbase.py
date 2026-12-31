"""Coinbase - Greenhouse public job board (coinbase.com/careers/positions is fed by it). Private sector."""
from scraper.boards import greenhouse, roles

ORG = "Coinbase"


def fetch():
    return roles(ORG, greenhouse(ORG, "coinbase"))
