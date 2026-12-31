"""Third Way (think tank) - careers page thirdway.org/careers, which lists its openings from
Recruitee (thirdway.recruitee.com); read through Recruitee's public offers API
(aijobs.boards_h.recruitee). Includes fellowships and internships (the tab's rules drop interns)."""
from aijobs.boards_h import recruitee
from scraper.boards import roles

ORG = "Third Way"


def fetch():
    return roles(ORG, recruitee(ORG, "thirdway"))
