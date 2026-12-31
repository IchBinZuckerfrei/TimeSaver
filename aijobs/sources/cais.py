"""Center for AI Safety (CAIS) - Greenhouse public job board (board token
centerforartificialintelligencesafetyinc; safe.ai/careers renders it in the browser). Moved here from
the 国际组织 tab at the user's request (2026-12-31). Watch list, so every posting stays (minus this
tab's rules)."""
from scraper.boards import greenhouse, roles

ORG = "CAIS"


def fetch():
    return roles(ORG, greenhouse(ORG, "centerforartificialintelligencesafetyinc", tz="America/Los_Angeles"))
