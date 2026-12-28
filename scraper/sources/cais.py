"""Center for AI Safety (CAIS) - Greenhouse public job board API
(board token: centerforartificialintelligencesafetyinc).

safe.ai/careers renders its list in the browser from this board. Full descriptions come
with the list (content=true); the board sets no application deadlines."""
from scraper.boards import greenhouse, standing

ORG = "CAIS"


def fetch():
    return standing(greenhouse(ORG, "centerforartificialintelligencesafetyinc",
                                 tz="America/Los_Angeles"))
