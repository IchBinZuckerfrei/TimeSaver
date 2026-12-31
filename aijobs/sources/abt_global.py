"""Abt Global (Abt Associates) - Oracle Recruiting Cloud (egpy.fa.us2.oraclecloud.com, site JoinAbt).

abtglobal.com/careers links its "Apply" button to this candidate-experience site. Read through
scraper.common.oracle (list plus one detail request per posting: grade, department, closing date,
description). Postings are worldwide (Abt's international development work)."""
from scraper.boards import roles
from scraper.common import oracle

ORG = "Abt Global"


def fetch():
    return roles(ORG, oracle(ORG, "egpy.fa.us2.oraclecloud.com", "JoinAbt"))
