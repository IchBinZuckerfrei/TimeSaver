"""VAST Data - data platform and storage for AI; Comeet careers API (company 43.001; the token
is public in vastdata.com/careers). Watch list. Not Tripo AI's parent VAST (see tripo_ai.py)."""
from aijobs.boards import comeet
from scraper.boards import roles

ORG = "VAST Data"


def fetch():
    return roles(ORG, comeet(ORG, "43.001", "34110453411D4968234168209C31D49"))
