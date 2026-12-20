"""IRENA (International Renewable Energy Agency) - Oracle Recruiting Cloud, site CX_1
on eexh.fa.em3.oraclecloud.com (the "ORC" platform its vacancy notices point to).

irena.org itself sits behind an Azure WAF that refuses scripted requests, but the Oracle
candidate-experience REST API is public. Details give the closing instant
(ExternalPostedEndDate, e.g. 2026-12-29T19:59Z = 23:59 Abu Dhabi), requisition type and the
full description."""
from scraper.common import oracle

ORG = "IRENA"


def fetch():
    return oracle(ORG, "eexh.fa.em3.oraclecloud.com", "CX_1")
