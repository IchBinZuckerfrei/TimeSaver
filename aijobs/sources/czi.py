"""Chan Zuckerberg Initiative - Greenhouse public job board (job-boards.greenhouse.io/chanzuckerberginitiative).

chanzuckerberg.com/careers/career-opportunities/ lists these same postings and links each to this board.
Biohub (biohub.org/careers) and Learning Commons (learningcommons.org/careers) have their own boards
and are separate organizations; only CZI's own board is read here. Private Sector tab, philanthropy."""
from scraper.boards import greenhouse, roles

ORG = "Chan Zuckerberg Initiative"


def fetch():
    return roles(ORG, greenhouse(ORG, "chanzuckerberginitiative"))
