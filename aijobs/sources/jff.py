"""Jobs for the Future (JFF) - Greenhouse public job board (job-boards.greenhouse.io/jobsforthefuture),
linked from jff.org/about/jff-careers/."""
from scraper.boards import greenhouse, roles

ORG = "JFF"


def fetch():
    return roles(ORG, greenhouse(ORG, "jobsforthefuture"))
