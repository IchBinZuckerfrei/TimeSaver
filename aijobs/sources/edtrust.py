"""The Education Trust (EdTrust) - ADP Workforce Now widget on edtrust.org/jobs-internships/
(recruitment-current-openings cid=9e2312b5-..., ccid=9200770504427_3). Public JSON list via
aijobs.boards_d.adp_wfn: title, locations, level, post date; no closing date; description from the
single-requisition endpoint."""
from aijobs.boards_d import adp_wfn, adp_wfn_describe
from scraper.boards import roles

ORG = "EdTrust"
CID = "9e2312b5-b5bd-498a-975d-1e1c12aead82"
CCID = "9200770504427_3"


def fetch():
    return roles(ORG, adp_wfn(ORG, CID, CCID))


def describe(job):
    return adp_wfn_describe(job, CID, CCID)
