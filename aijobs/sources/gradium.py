"""Gradium - Homerun feed (gradium.homerun.co). Watch list."""
from aijobs.boards import homerun
from scraper.boards import roles

ORG = "Gradium"


def fetch():
    return roles(ORG, homerun(ORG, "gradium"))
