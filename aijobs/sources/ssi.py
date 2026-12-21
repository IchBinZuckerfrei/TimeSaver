"""SSI - Safe Superintelligence; Ashby public job board (jobs.ashbyhq.com/ssi). Its one
posting (Member of Technical Staff) is unlisted, linked only from ssi.inc, so the board API shows
none for now. Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "SSI"


def fetch():
    return roles(ORG, ashby(ORG, "ssi"))
