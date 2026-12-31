"""New America (think tank) - careers page newamerica.org/careers/ (the user's /jobs/ redirects
there) links to its JazzHR page newamerica.applytojob.com/apply (aijobs.boards_h.jazzhr).
The list has location and department only (no dates); the posting page is the description."""
from aijobs.boards_h import jazzhr, jazzhr_describe
from scraper.boards import roles

ORG = "New America"
describe = jazzhr_describe


def fetch():
    return roles(ORG, jazzhr(ORG, "newamerica"))
