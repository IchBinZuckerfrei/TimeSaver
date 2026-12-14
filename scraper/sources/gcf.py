"""Green Climate Fund.

Staff/intern vacancies: Oracle Recruiting Cloud (jobs.greenclimate.fund ->
iaayou.fa.ocs.oraclecloud.com, site CX_1001).
Consultancies: separate SAP SuccessFactors career site (jobs.consultant.greenclimate.fund).
"""
from scraper.common import oracle, successfactors

ORG = "GCF"


def fetch():
    return (oracle(ORG, "iaayou.fa.ocs.oraclecloud.com", "CX_1001",
                   job_url="https://jobs.greenclimate.fund/en/sites/CX_1001/job/%s")
            + successfactors(ORG, "https://jobs.consultant.greenclimate.fund",
                             default_grade="Consultant", id_prefix="c"))
