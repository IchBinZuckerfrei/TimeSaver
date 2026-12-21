"""Eka Robotics - Ashby public job board (jobs.ashbyhq.com/ekarobotics). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Eka Robotics"


def fetch():
    return roles(ORG, ashby(ORG, "ekarobotics"))
