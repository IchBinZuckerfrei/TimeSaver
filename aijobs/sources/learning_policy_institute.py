"""Learning Policy Institute - Greenhouse board learningpolicyinstitute (embedded on
learningpolicyinstitute.org/about/careers)."""
from scraper.boards import greenhouse, roles

ORG = "Learning Policy Institute"


def fetch():
    return roles(ORG, greenhouse(ORG, "learningpolicyinstitute"))
