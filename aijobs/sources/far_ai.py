"""FAR.AI - AI safety research nonprofit; Ashby public job board (jobs.ashbyhq.com/far.ai, embedded on
far.ai/careers). Moved here from the 国际组织 tab at the user's request (2026-12-31: 「far ai放到private
sector」). Watch list, so every posting stays (minus this tab's rules)."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "FAR.AI"


def fetch():
    return roles(ORG, ashby(ORG, "far.ai"))
