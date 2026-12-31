"""JPMorgan Chase - Oracle Recruiting Cloud (jpmc.fa.oraclecloud.com, site CX_1001), ~6,100 postings,
200 a request. The list carries no description: describe() reads the requisition details."""
from aijobs.boards_b import oracle_describer, oracle_list
from scraper.boards import roles

ORG = "JPMorgan Chase"
HOST, SITE = "jpmc.fa.oraclecloud.com", "CX_1001"
describe = oracle_describer(HOST, SITE)


def fetch():
    return roles(ORG, oracle_list(
        ORG, HOST, SITE, "https://%s/hcmUI/CandidateExperience/en/sites/%s/job/%%s" % (HOST, SITE)))
