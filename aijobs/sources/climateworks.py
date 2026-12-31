"""ClimateWorks Foundation - Workable public widget API (account: climateworks-foundation-1).

climateworks.org/careers embeds the Workable widget by numeric account id (489687); its
postings live at apply.workable.com/climateworks-foundation-1/, whose widget endpoint returns
every published job with the full description HTML. Workable exposes no closing date. Moved here
from the 国际组织 tab at the user's request (2026-12-31); expressions of interest go (boards.roles)."""
from scraper.boards import roles
from scraper.common import workable

ORG = "ClimateWorks"


def fetch():
    return roles(ORG, workable(ORG, "climateworks-foundation-1"))
