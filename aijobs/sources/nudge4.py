"""Nudge4 Solutions Lab (University of Virginia) - UVA's careers site jobs.virginia.edu, a Phenom People front end over
Workday (uva.wd1.myworkdayjobs.com/UVAJobs, which challenges scripts; the Phenom site answers). Searched
through the site's own widgets API (POST /widgets, refineSearch) with the centre's name (Nudge4, Nudge4 Solutions Lab); every hit's
posting page is read and kept only if its title or text names the centre (the search matches words, not
phrases). The list has no unit or closing date; posted date and location are filled, the description is
the posting page's."""
from aijobs.boards_i import phenom
from scraper.boards import roles

ORG = "Nudge4 Solutions Lab"
HOST = "jobs.virginia.edu"
KEYWORDS = ['Nudge4', 'Nudge4 Solutions Lab']
NAMES = ['(?i)Nudge4']


def fetch():
    return roles(ORG, phenom(ORG, HOST, KEYWORDS, NAMES))
