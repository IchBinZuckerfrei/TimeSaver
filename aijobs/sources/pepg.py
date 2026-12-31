"""Program on Education Policy and Governance (HKS / HGSE) - Harvard University's careers site (careers.harvard.edu), which is a front end over
SmartRecruiters (jobs.smartrecruiters.com/HarvardUniversity; public postings API). The centre has no
postings page of its own. The list has no unit, so every posting of the Graduate School of
Education and the Kennedy School is read in full and kept only if its title, department or text names
the centre (aijobs.boards_i.harvard). Zero postings name it now, so this returns []."""
from aijobs.boards_i import harvard
from scraper.boards import roles

ORG = "Harvard PEPG"
NAMES = ['(?i)Program on Education Policy and Governance', '\\bPEPG\\b']


def fetch():
    return roles(ORG, harvard(ORG, NAMES))
