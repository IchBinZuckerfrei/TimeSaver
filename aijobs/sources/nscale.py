"""Nscale - AI cloud (neocloud); Greenhouse EU job board (job-boards.eu.greenhouse.io/
nscaleoperationsukltd, listed on nscale.com/open-positions). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Nscale"


def fetch():
    return roles(ORG, greenhouse(ORG, "nscaleoperationsukltd"))
