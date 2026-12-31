"""Save the Children International - Oracle Recruiting Cloud (hcri.fa.em2.oraclecloud.com, site CX_1),
the "apply" system behind savethechildren.net/careers (HCRI = Humanitarian Charity Recruitment
International, the shared services company of Save the Children International). About 100
postings, mostly country-office and field posts. common.oracle reads the list and one detail
request per posting (department, contract type, closing date, description)."""
from scraper.boards import roles
from scraper.common import oracle

ORG = "Save the Children"


def fetch():
    return roles(ORG, oracle(ORG, "hcri.fa.em2.oraclecloud.com", "CX_1"))
