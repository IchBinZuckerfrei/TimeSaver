"""Policy Analysis for California Education (PACE) (Stanford) - Stanford Careers (careersearch.stanford.edu), Oracle Recruiting Cloud (site "stanford").
PACE's own page (edpolicyinca.org/careers) says no current openings and points to Stanford Careers. Searched through the REST API: every posting of the Graduate School of Education (the organization
facet, found by a keyword search) plus a keyword search for nothing (organization only); the detail record of each is read and
kept only if its title, department or text names the centre (the keyword search matches words, not
phrases). Zero postings name it now, so this returns []. Descriptions come from the detail record;
no closing date is stated."""
from aijobs.boards_i import oracle_org_ids, oracle_search
from scraper.boards import roles

ORG = "Stanford PACE"
HOST = "careersearch.stanford.edu"
SITE = "stanford"
KEYWORDS = []
NAMES = ['Policy Analysis for California Education', '\\bPACE\\b']


def fetch():
    gse = oracle_org_ids(HOST, SITE, "Graduate School of Education", r"Graduate School of Education")
    return roles(ORG, oracle_search(ORG, HOST, SITE, KEYWORDS, NAMES, organization_ids=gse))
