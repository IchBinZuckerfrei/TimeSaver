"""Bellwether (Bellwether Education Partners) - Greenhouse board "bellwethereducationpartners",
shown on bellwether.org/careers/ (robots.txt allows all, Crawl-delay 10)."""
from scraper.boards import greenhouse, roles

ORG = "Bellwether"


def fetch():
    return roles(ORG, greenhouse(ORG, "bellwethereducationpartners"))
