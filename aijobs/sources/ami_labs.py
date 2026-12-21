"""AMI Labs - Ashby public job board (jobs.ashbyhq.com/ami). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "AMI Labs"


def fetch():
    return roles(ORG, ashby(ORG, "ami"))
