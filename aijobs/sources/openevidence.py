"""OpenEvidence - medical AI; Ashby public job board (api slug "openevidence"). Watch list.
openevidence.com refuses automated requests, and the board lists no postings at the moment
(investor job boards show older ones); they appear here once the board lists them again."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "OpenEvidence"


def fetch():
    return roles(ORG, ashby(ORG, "openevidence"))
