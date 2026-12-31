"""Child Trends - ADP Workforce Now career centre (childtrends.org/careers/job-openings lists the same
requisitions and links each to workforcenow.adp.com, cid 70c1bbee-...). Public JSON, see
aijobs.boards_g.adp; the description comes from the requisition's detail (describe()). The site itself
(Vercel) sometimes answers with a security checkpoint after repeated requests; the ADP API is separate
and is what is read. Postings state no closing date."""
from aijobs.boards_g import adp, adp_describe
from scraper.boards import roles

ORG = "Child Trends"
CID = "70c1bbee-a65c-4b42-bb04-9dcb8a73868a"
describe = adp_describe(CID)  # used by details.py


def fetch():
    return roles(ORG, adp(ORG, CID))
