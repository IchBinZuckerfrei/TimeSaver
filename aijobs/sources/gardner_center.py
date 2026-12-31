"""John W. Gardner Center for Youth and Their Communities (Stanford) - Stanford Careers (careersearch.stanford.edu), Oracle Recruiting Cloud (site "stanford").
Its site lists no jobs page. Searched through the REST API: every posting of the Graduate School of Education (the organization
facet, found by a keyword search) plus a keyword search for Gardner; the detail record of each is read and
kept only if its title, department or text names the centre (the keyword search matches words, not
phrases). Zero postings name it now, so this returns []. Descriptions come from the detail record;
no closing date is stated."""
from aijobs.boards_i import oracle_org_ids, oracle_search
from scraper.boards import roles

ORG = "Gardner Center"
HOST = "careersearch.stanford.edu"
SITE = "stanford"
KEYWORDS = ['Gardner']
NAMES = ['Gardner Center']


def fetch():
    gse = oracle_org_ids(HOST, SITE, "Graduate School of Education", r"Graduate School of Education")
    return roles(ORG, oracle_search(ORG, HOST, SITE, KEYWORDS, NAMES, organization_ids=gse))
