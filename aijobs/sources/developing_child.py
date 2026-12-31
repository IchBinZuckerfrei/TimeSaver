"""Center on the Developing Child at Harvard University - its careers page
(developingchild.harvard.edu/about-us/careers/) says staff roles are applied for on Harvard Careers
(careers.harvard.edu, a front end over SmartRecruiters, jobs.smartrecruiters.com/HarvardUniversity) and
lists "Staff Openings" / "Student Openings" itself ("There are no open positions at this time" now).
The postings come from Harvard's public SmartRecruiters API: every posting of the Graduate School of
Education, the Kennedy School and the Faculty of Arts and Sciences is read in full and kept if it names the
centre (aijobs.boards_i.harvard). The page is fetched to check its layout is still there: it raises if the
"Staff Openings" section is gone."""
from aijobs.boards_i import harvard
from scraper.boards import roles
from scraper.common import get, text, soup

ORG = "Center on the Developing Child"
NAMES = [r"(?i)Center on the Developing Child"]
PAGE = "https://developingchild.harvard.edu/about-us/careers/"


def fetch():
    page = text(soup(get(PAGE).text))
    if "Staff Openings" not in page:
        raise RuntimeError("Developing Child careers page layout changed")
    return roles(ORG, harvard(ORG, NAMES, schools=("Graduate School of Education", "Kennedy School",
                                                   "Faculty of Arts and Sciences")))
