"""Waymo - Greenhouse public job board (job-boards.greenhouse.io/waymo). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Waymo"


def fetch():
    return roles(ORG, greenhouse(ORG, "waymo"))
