"""ClimateWorks Foundation - Workable public widget API (account: climateworks-foundation-1).

climateworks.org/careers embeds the Workable widget by numeric account id (489687); its
postings live at apply.workable.com/climateworks-foundation-1/, whose widget endpoint returns
every published job with the full description HTML. Workable exposes no closing date."""
from scraper.boards import standing
from scraper.common import workable

ORG = "ClimateWorks"


def fetch():
    return standing(workable(ORG, "climateworks-foundation-1"))
