"""Goldman Sachs - higher.gs.com/roles; the site's own GraphQL API (api-higher.gs.com), experiences
PROFESSIONAL and EARLY_CAREER (no posting dates). describe() reads the role's descriptionHtml."""
from aijobs.boards_b import goldman, goldman_describe
from scraper.boards import roles

ORG = "Goldman Sachs"
describe = goldman_describe


def fetch():
    return roles(ORG, goldman(ORG))
