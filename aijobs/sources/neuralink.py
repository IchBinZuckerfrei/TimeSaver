"""Neuralink - Greenhouse public job board (boards-api.greenhouse.io/v1/boards/neuralink), the system behind
neuralink.com/careers. Watch list (private sector)."""
from scraper.boards import greenhouse, roles

ORG = "Neuralink"


def fetch():
    return roles(ORG, greenhouse(ORG, "neuralink"))
