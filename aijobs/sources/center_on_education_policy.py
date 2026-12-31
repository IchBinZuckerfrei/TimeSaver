"""Center on Education Policy (George Washington University) - GW's staff careers, PeopleAdmin (www.gwu.jobs;
careers.gwu.edu links to it). The centre's own site (cep-dc.org) answered 525. Searched by "Center on Education
Policy" (word search, every hit's page is read) and kept only if the title or text names the centre. Zero now,
so []; the search form is checked so a layout change raises."""
from aijobs.boards_i import peopleadmin
from scraper.boards import roles

ORG = "Center on Education Policy"


def fetch():
    return roles(ORG, peopleadmin(ORG, "www.gwu.jobs", ["Center on Education Policy"],
                                  [r"Center on Education Policy"]))
