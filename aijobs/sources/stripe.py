"""Stripe - Greenhouse public job board (job-boards.greenhouse.io/stripe). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Stripe"


def fetch():
    return roles(ORG, greenhouse(ORG, "stripe"))
