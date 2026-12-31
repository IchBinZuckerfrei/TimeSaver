"""ITHAKA (Ithaka S+R, JSTOR, Portico) - Greenhouse board "ithaka" (job-boards.greenhouse.io/ithaka),
embedded on ithaka.org/careers/ (posting pages are ithaka.org/job/<id>?gh_jid=<id>). The board is
ITHAKA-wide: Ithaka S+R research roles are not separated from JSTOR / Portico / corporate ones
(the departments are Finance, Legal, Product Engineering, ...), so all postings are kept."""
from scraper.boards import greenhouse, roles

ORG = "ITHAKA"


def fetch():
    return roles(ORG, greenhouse(ORG, "ithaka"))
