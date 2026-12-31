"""WeRide - Lever board (weride.ai/careers links to jobs.lever.co/weride). Private sector.
WeRide's China hiring runs on Moka (app.mokahr.com/apply/jingchi/2138, a JS app), not read."""
from scraper.boards import lever, roles

ORG = "WeRide"


def fetch():
    return roles(ORG, lever(ORG, "weride"))
