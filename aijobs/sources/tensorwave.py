"""TensorWave - Ashby public job board (jobs.ashbyhq.com/tensorwave). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "TensorWave"


def fetch():
    return roles(ORG, ashby(ORG, "tensorwave"))
