"""Education Research Alliance for New Orleans (Tulane) - Tulane's careers site (jobs.tulane.edu redirects to
tulane-ibqejb.fa.ocs.oraclecloud.com, Oracle Recruiting Cloud, site CX_1). The centre has no jobs page
(educationresearchalliancenola.org lists none). Searched through the REST API by keyword ("Alliance" is a
rare word on Tulane's postings; the search matches words, not phrases) and every hit's detail record is kept
only if its title, department or text names the Education Research Alliance. Zero postings now, so []."""
from aijobs.boards_i import oracle_search
from scraper.boards import roles

ORG = "ERA New Orleans"
HOST = "tulane-ibqejb.fa.ocs.oraclecloud.com"


def fetch():
    return roles(ORG, oracle_search(ORG, HOST, "CX_1", ["Alliance", "ERA-NOLA"],
                                    [r"Education Research Alliance", r"ERA-NOLA", r"\bERA-New Orleans"]))
