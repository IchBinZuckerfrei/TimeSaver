"""NBER - its own openings (research assistants, post-docs, staff), ADP Workforce Now career centre
(cid 62bc21f7-..., linked from nber.org/career-resources/staff-positions-nber and
.../research-assistant-positions-nber). Public JSON, see aijobs.boards_g.adp; description from the
requisition's detail (describe()). NBER's pages for RAs and staff are hand-edited lists of the same
ADP links; the one call that is not on ADP (a post-doc call under /calls-papers-and-proposals/) is not
read. "RA Positions - not at the NBER" (economists hiring elsewhere) is not NBER's and is left out.
Postings state no closing date."""
from aijobs.boards_g import adp, adp_describe
from scraper.boards import roles

ORG = "NBER"
CID = "62bc21f7-1c83-4bca-8f15-c70a9edae2c5"
describe = adp_describe(CID)  # used by details.py


def fetch():
    return roles(ORG, adp(ORG, CID))
