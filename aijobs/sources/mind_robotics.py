"""Mind Robotics - Ashby public job board (jobs.ashbyhq.com/mindrobotics). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Mind Robotics"


def fetch():
    return roles(ORG, ashby(ORG, "mindrobotics"))
