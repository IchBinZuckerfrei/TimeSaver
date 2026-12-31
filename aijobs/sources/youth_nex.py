"""Youth-Nex (UVA Center to Promote Effective Youth Development) (University of Virginia) - UVA's careers site jobs.virginia.edu, a Phenom People front end over
Workday (uva.wd1.myworkdayjobs.com/UVAJobs, which challenges scripts; the Phenom site answers). Searched
through the site's own widgets API (POST /widgets, refineSearch) with the centre's name (Youth-Nex); every hit's
posting page is read and kept only if its title or text names the centre (the search matches words, not
phrases). The list has no unit or closing date; posted date and location are filled, the description is
the posting page's."""
from aijobs.boards_i import phenom
from scraper.boards import roles

ORG = "Youth-Nex"
HOST = "jobs.virginia.edu"
KEYWORDS = ['Youth-Nex']
NAMES = ['(?i)Youth-Nex']


def fetch():
    return roles(ORG, phenom(ORG, HOST, KEYWORDS, NAMES))
