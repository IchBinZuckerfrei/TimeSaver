"""Uber - Oracle Recruiting Cloud (iaziqy.fa.ocs.oraclecloud.com, site UberCareers) behind
uber.com/global/en/careers/list/<id>/ (the careers page renders its list client-side).
describe() reads the requisition details."""
from aijobs.boards_b import oracle_describer, oracle_list
from scraper.boards import roles

ORG = "Uber"
HOST, SITE = "iaziqy.fa.ocs.oraclecloud.com", "UberCareers"
describe = oracle_describer(HOST, SITE)


def fetch():
    return roles(ORG, oracle_list(ORG, HOST, SITE, "https://www.uber.com/global/en/careers/list/%s/"))
