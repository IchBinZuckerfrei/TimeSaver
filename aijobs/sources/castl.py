"""Center for Advanced Study of Teaching and Learning (CASTL) (University of Virginia) - UVA's careers site jobs.virginia.edu, a Phenom People front end over
Workday (uva.wd1.myworkdayjobs.com/UVAJobs, which challenges scripts; the Phenom site answers). Searched
through the site's own widgets API (POST /widgets, refineSearch) with the centre's name (CASTL); every hit's
posting page is read and kept only if its title or text names the centre (the search matches words, not
phrases). The list has no unit or closing date; posted date and location are filled, the description is
the posting page's."""
from aijobs.boards_i import phenom
from scraper.boards import roles

ORG = "CASTL"
HOST = "jobs.virginia.edu"
KEYWORDS = ['CASTL']
NAMES = ['\\bCASTL\\b', '(?i)Center for Advanced Study of Teaching and Learning']


def fetch():
    return roles(ORG, phenom(ORG, HOST, KEYWORDS, NAMES))
