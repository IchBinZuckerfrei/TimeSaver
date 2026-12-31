"""One Tree Planted - BambooHR (onetreeplanted.bamboohr.com), embedded on onetreeplanted.org/pages/careers
(a Shopify page whose job widget is BambooHR's embed.js). Read through aijobs.boards_e.bamboohr:
the careers list JSON plus one detail JSON per posting (posting date, description). No closing date."""
from aijobs.boards_e import bamboohr
from scraper.boards import roles

ORG = "One Tree Planted"


def fetch():
    return roles(ORG, bamboohr(ORG, "onetreeplanted"))
