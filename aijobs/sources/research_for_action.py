"""Research for Action - ADP Workforce Now career centre (cid 672697df-...), linked from
researchforaction.org/careers. Public JSON, see aijobs.boards_g.adp; description from the
requisition's detail (describe()). No closing dates."""
from aijobs.boards_g import adp, adp_describe
from scraper.boards import roles

ORG = "Research for Action"
CID = "672697df-5c45-42d2-9198-e958445cada6"
describe = adp_describe(CID)  # used by details.py


def fetch():
    return roles(ORG, adp(ORG, CID))
