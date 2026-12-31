"""Education First - Workable board (account id 583235), embedded on
education-first.com/about/our-culture/ ("Careers"; /careers answers 404). Public widget API
(apply.workable.com/api/v1/widget/accounts/583235) through scraper.common.workable, with
descriptions and published dates."""
from scraper.boards import roles
from scraper.common import workable

ORG = "Education First"


def fetch():
    return roles(ORG, workable(ORG, "583235"))
