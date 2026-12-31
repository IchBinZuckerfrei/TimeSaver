"""DoorDash - Greenhouse public job board "doordashusa" (careersatdoordash.com answers 403 to scripts, the board API does not). Private sector."""
from scraper.boards import greenhouse, roles

ORG = "DoorDash"


def fetch():
    return roles(ORG, greenhouse(ORG, "doordashusa"))
